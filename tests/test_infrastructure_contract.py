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
