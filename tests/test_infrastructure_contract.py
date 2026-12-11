from __future__ import annotations

from pathlib import Path
import re

REPO_ROOT = Path(__file__).resolve().parents[1]
TERRAFORM_DIR = REPO_ROOT / "terraform"


def _read_tf(name: str) -> str:
    return (TERRAFORM_DIR / name).read_text(encoding="utf-8")


def test_lambda_architecture_is_explicitly_x86_64() -> None:
    for filename in ("demo_lambda.tf", "orchestrator_lambda.tf"):
        source = _read_tf(filename)
        assert re.search(r'architectures\s*=\s*\["x86_64"\]', source)


def test_orchestrator_injects_patch_limit_matching_python_default() -> None:
    source = _read_tf("orchestrator_lambda.tf")
    assert re.search(r'MAX_PATCH_CHARS\s*=\s*"2000"', source)


def test_orchestrator_lambda_timeout_has_model_retry_headroom() -> None:
    variables = _read_tf("variables.tf")
    timeout_block = re.search(
        r'variable "orchestrator_lambda_timeout" \{(?P<body>.*?)\n\}',
        variables,
        re.S,
    )
    assert timeout_block is not None
    assert re.search(r'default\s*=\s*120', timeout_block.group("body"))
    assert re.search(r'var\.orchestrator_lambda_timeout\s*<=\s*900', timeout_block.group("body"))


def test_numeric_lambda_and_runtime_settings_reject_fractional_values() -> None:
    variables = _read_tf("variables.tf")
    for name in (
        "demo_lambda_memory_size",
        "demo_lambda_timeout",
        "orchestrator_lambda_memory_size",
        "orchestrator_lambda_timeout",
        "log_lookback_minutes",
        "max_log_lines",
        "max_input_chars",
        "max_output_tokens",
    ):
        block = re.search(rf'variable "{name}" \{{(?P<body>.*?)\n\}}', variables, re.S)
        assert block is not None
        assert re.search(rf'floor\(var\.{name}\)\s*==\s*var\.{name}', block.group("body"))


def test_bedrock_policy_is_direct_and_nova_pro_is_opt_in() -> None:
    iam = _read_tf("iam.tf")
    locals_source = _read_tf("locals.tf")
    variables = _read_tf("variables.tf")

    assert "foundation-model/amazon.nova-lite-v1:0" in locals_source
    assert "enable_nova_pro_fallback" in variables
    assert re.search(
        r'var\.enable_nova_pro_fallback\s*\?\s*\[.*foundation-model/amazon\.nova-pro-v1:0.*\]\s*:\s*\[\]',
        locals_source,
        re.S,
    )
    assert re.search(r'default\s*=\s*false', variables)
    assert "foundation-model/amazon.nova-pro-v1:0" in locals_source
    assert "bedrock_inference_profile_arn" not in iam + locals_source
    assert "bedrock:InvokeModelWithResponseStream" not in iam
    assert '"bedrock:InvokeModel"' in iam
    assert "bedrock:InvokeModelWithResponseStream" not in iam
    assert "foundation-model/*" not in iam + locals_source


def test_operational_alarms_cover_orchestrator_eventbridge_and_coordination_failures() -> None:
    source = _read_tf("operations.tf")
    assert 'aws_cloudwatch_metric_alarm" "orchestrator_errors' in source
    assert 'aws_cloudwatch_metric_alarm" "eventbridge_failed_invocations' in source
    assert 'aws_cloudwatch_metric_alarm" "eventbridge_dlq_messages' in source
    assert 'aws_cloudwatch_metric_alarm" "orchestrator_async_failures' in source
    assert 'aws_cloudwatch_metric_alarm" "coordination_throttles' in source
    assert 'aws_sns_topic" "operations' in source
    assert 'aws_budgets_budget" "monthly_cost' in source
    assert 'threshold                  = 80' in source
    assert 'threshold                  = 100' in source
    assert 'subscriber_email_addresses = [var.operations_email]' in source
    assert 'aws_lambda_function.orchestrator.function_name' in source
    assert 'aws_dynamodb_table.incident_coordination.name' in source
    assert 'local.eventbridge_rule_name' in source


def test_failure_destination_delivery_failures_are_alarmed_separately() -> None:
    source = _read_tf("operations.tf")

    assert 'aws_cloudwatch_metric_alarm" "eventbridge_dlq_delivery_failures' in source
    assert 'metric_name         = "InvocationsFailedToBeSentToDLQ"' in source
    assert 'aws_cloudwatch_metric_alarm" "lambda_destination_delivery_failures' in source
    assert 'metric_name         = "DestinationDeliveryFailures"' in source
    assert 'FunctionName = aws_lambda_function.orchestrator.function_name' in source


def test_failure_queues_do_not_have_an_unreviewed_automatic_consumer() -> None:
    all_tf = "\\n".join(path.read_text(encoding="utf-8") for path in TERRAFORM_DIR.glob("*.tf"))
    assert 'resource "aws_lambda_event_source_mapping"' not in all_tf


def test_failure_queues_have_distinct_destinations_retention_and_protection() -> None:
    eventbridge = _read_tf("eventbridge.tf")
    invoke_config = _read_tf("orchestrator_lambda.tf")

    queue_blocks = re.findall(
        r'resource\s+"aws_sqs_queue"\s+"(?P<name>orchestrator(?:_async_failure)?_dlq)"\s*\{(?P<body>.*?)\n\}',
        eventbridge,
        re.S,
    )
    assert {name for name, _body in queue_blocks} == {
        "orchestrator_dlq",
        "orchestrator_async_failure_dlq",
    }
    for _name, body in queue_blocks:
        assert re.search(r'message_retention_seconds\s*=\s*1209600', body)
        assert re.search(r'sqs_managed_sse_enabled\s*=\s*true', body)
        assert re.search(r'prevent_destroy\s*=\s*true', body)

    eventbridge_target = re.search(
        r'resource\s+"aws_cloudwatch_event_target"\s+"orchestrator"\s*\{(?P<body>.*?)\n\}',
        eventbridge,
        re.S,
    )
    assert eventbridge_target is not None
    assert "aws_sqs_queue.orchestrator_dlq.arn" in eventbridge_target.group("body")
    assert "orchestrator_async_failure_dlq" not in eventbridge_target.group("body")
    assert "aws_sqs_queue.orchestrator_async_failure_dlq.arn" in invoke_config
    assert "aws_sqs_queue.orchestrator_dlq.arn" not in invoke_config


def test_eventbridge_target_has_encrypted_dlq_and_scoped_send_policy() -> None:
    eventbridge = _read_tf("eventbridge.tf")
    assert 'aws_sqs_queue" "orchestrator_dlq' in eventbridge
    assert "dead_letter_config" in eventbridge
    assert 'aws_sqs_queue_policy" "orchestrator_dlq' in eventbridge
    assert '"events.amazonaws.com"' in eventbridge
    assert '"sqs:SendMessage"' in eventbridge
    assert "aws_cloudwatch_event_rule.demo_alarm.arn" in eventbridge
    assert re.search(r'sqs_managed_sse_enabled\s*=\s*true', eventbridge)


def test_lambda_archives_exclude_sensitive_and_nonruntime_files() -> None:
    source = _read_tf("data.tf")
    blocks = re.findall(
        r'data\s+"archive_file"\s+"(?:demo_lambda|orchestrator_lambda)"\s*\{'
        r'(?P<body>.*?)(?=\ndata\s+"archive_file"|\Z)',
        source,
        re.S,
    )
    assert len(blocks) == 2
    assert all(re.search(r'excludes\s*=\s*local\.lambda_package_excludes', body) for body in blocks)
    assert 'output_path = "${path.module}/.builds/phase-l/demo_lambda.zip"' in source
    assert 'output_path = "${path.module}/.builds/phase-l/orchestrator_lambda.zip"' in source
    builder = (REPO_ROOT / "scripts" / "build_lambda_packages.py").read_text(encoding="utf-8")
    assert '".builds" / "phase-l"' in builder

    locals_source = _read_tf("locals.tf")
    excludes = re.search(
        r'lambda_package_excludes\s*=\s*\[(?P<items>.*?)\]', locals_source, re.S
    )
    assert excludes is not None
    required_excludes = {
        "__pycache__",
        "**/__pycache__/**",
        "*.pyc",
        "**/*.pyc",
        ".env",
        ".env.*",
        "**/.env",
        "**/.env.*",
        ".aws",
        "**/.aws",
        "**/.aws/**",
        ".netrc",
        "**/.netrc",
        "secrets",
        "**/secrets",
        "**/secrets/**",
        "tokens",
        "**/tokens",
        "**/tokens/**",
        "credentials",
        "**/credentials",
        "credentials.*",
        "**/credentials.*",
        "github_token",
        "github_token.*",
        "**/github_token",
        "**/github_token.*",
        "github-token",
        "github-token.*",
        "**/github-token",
        "**/github-token.*",
        "*.secret",
        "**/*.secret",
        "*.pem",
        "**/*.pem",
        "*.key",
        "**/*.key",
        "*.p12",
        "**/*.p12",
        "*.pfx",
        "**/*.pfx",
        "*.tfstate*",
        "**/*.tfstate*",
        "*.tfvars*",
        "**/*.tfvars*",
        "*.tf",
        "**/*.tf",
        "*.zip",
        "**/*.zip",
        ".git",
        "**/.git/**",
        ".terraform",
        "**/.terraform/**",
        "tests",
        "**/tests/**",
        "fixtures",
        "**/fixtures/**",
    }
    assert required_excludes <= set(re.findall(r'"([^"]+)"', excludes.group("items")))


def test_archive_output_parent_is_versioned_for_a_fresh_checkout() -> None:
    build_root = REPO_ROOT / "terraform" / ".builds"
    phase_output = build_root / "phase-l"
    gitignore = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")

    assert (build_root / ".gitkeep").is_file()
    assert (phase_output / ".gitkeep").is_file()
    assert "!terraform/.builds/.gitkeep" in gitignore
    assert "!terraform/.builds/phase-l/" in gitignore
    assert "!terraform/.builds/phase-l/.gitkeep" in gitignore


def test_nova_pro_model_selection_requires_opt_in_iam_permission() -> None:
    orchestrator = _read_tf("orchestrator_lambda.tf")
    assert re.search(
        r'lifecycle\s*\{.*?precondition\s*\{.*?condition\s*=\s*'
        r'var\.bedrock_model_id\s*!=\s*"amazon\.nova-pro-v1:0"\s*\|\|\s*'
        r'var\.enable_nova_pro_fallback',
        orchestrator,
        re.S,
    )
    assert "Nova Pro requires enable_nova_pro_fallback = true" in orchestrator


def test_github_token_parameter_is_out_of_terraform_resource_state() -> None:
    assert not re.search(
        r'resource\s+"aws_ssm_parameter"',
        "\n".join(path.read_text(encoding="utf-8") for path in TERRAFORM_DIR.glob("*.tf")),
    )
    outputs = _read_tf("outputs.tf")
    assert 'value       = var.github_token_parameter_name' in outputs


def test_allowed_files_description_is_evidence_read_only() -> None:
    variables = _read_tf("variables.tf")
    assert 'description = "Allowlist of repository file paths the Orchestrator may read as evidence; patch validation independently restricts writes."' in variables


def test_terraform_environment_keys_match_python_configuration_contract() -> None:
    orchestrator = _read_tf("orchestrator_lambda.tf")
    config = (REPO_ROOT / "lambda" / "orchestrator" / "config.py").read_text(
        encoding="utf-8"
    )
    env_block = re.search(r'environment\s*\{\s*variables\s*=\s*\{(?P<body>.*?)\n\s*\}', orchestrator, re.S)
    assert env_block is not None
    terraform_keys = set(re.findall(r'^\s*([A-Z][A-Z0-9_]*)\s*=', env_block.group("body"), re.M))
    python_keys = set(re.findall(r'env_map\.get\("([A-Z][A-Z0-9_]*)"', config))
    python_keys.update(re.findall(r'_parse_positive_int\(\s*env_map,\s*"([A-Z][A-Z0-9_]*)"', config))
    python_keys.update(re.findall(r'_parse_allowed_files\(env_map\.get\("([A-Z][A-Z0-9_]*)"', config))
    optional_or_runtime = {"AWS_REGION", "AWS_DEFAULT_REGION", "GITHUB_API_BASE_URL"}
    assert terraform_keys == python_keys - optional_or_runtime
    assert "AWS_REGION" not in terraform_keys
