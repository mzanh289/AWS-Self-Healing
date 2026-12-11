from __future__ import annotations

from pathlib import Path
import re

REPO_ROOT = Path(__file__).resolve().parents[1]


def _read(relative_path: str) -> str:
    return (REPO_ROOT / relative_path).read_text(encoding="utf-8")


def test_readme_inventory_matches_current_test_and_infrastructure_scope() -> None:
    readme = _read("README.md")
    test_files = list((REPO_ROOT / "tests").glob("test_*.py"))
    variables = _read("terraform/variables.tf")
    variable_count = len(re.findall(r'^variable\s+"', variables, re.M))

    assert f"{len(test_files)} test module pytest" in readme
    assert f"{variable_count} biến" in readme
    assert "operations_email" in readme
    assert "monthly_budget_limit_usd" in readme
    assert "DynamoDB on-demand table" in readme
    assert "AWS Budget" in readme


def test_cleanup_document_preserves_protected_resources_and_avoids_unconditional_destroy() -> None:
    cleanup = _read("workshop/cleanup.md").lower()

    assert "prevent_destroy" in cleanup
    assert "incident-coordination" in cleanup
    assert "eventbridge" in cleanup and "dlq" in cleanup
    assert "not an instruction to run `terraform destroy`" in cleanup
    assert "owner authorization" in cleanup
    assert "pending" in cleanup and "lease" in cleanup


def test_cost_document_includes_all_currently_defined_cost_resources() -> None:
    cost = _read("docs/cost-estimation.md").lower()

    for service in ("dynamodb", "sqs", "sns", "aws budgets", "amazon bedrock"):
        assert service in cost
    assert "8 cloudwatch metric alarms" in cost
    assert "2 encrypted sqs failure queues" in cost
    assert "lambda asynchronous execution-failure destination" in cost
    assert "eventbridge dlq delivery failure" in cost
    assert "lambda failure-queue depth" in cost
    assert "120 seconds" in cost
    assert "not a spending cap" in cost
    assert "not live verified" in cost


def test_workshop_testing_docs_describe_current_suite_and_coordination_behavior() -> None:
    testing = _read("workshop/testing.md").lower()
    test_files = list((REPO_ROOT / "tests").glob("test_*.py"))

    assert f"{len(test_files)} pytest modules" in testing
    assert "dynamodb" in testing
    assert "exactly-once" in testing
    assert "not verified" in testing


def test_workshop_has_fifteen_structurally_bilingual_lessons_and_failure_paths() -> None:
    lessons = _read("workshop/lessons.vi-en.md")
    headings = list(re.finditer(r"^## (\d+)\. ", lessons, re.M))
    assert [int(match.group(1)) for match in headings] == list(range(1, 16))

    for index, heading in enumerate(headings):
        end = headings[index + 1].start() if index + 1 < len(headings) else lessons.find("## Evidence and parity note", heading.end())
        section = lessons[heading.start():end]
        for label in ("Mục tiêu:", "Objective:", "Prerequisites /", "Steps /", "Expected /", "Troubleshooting /"):
            assert label in section, f"Lesson {heading.group(1)} missing bilingual structure: {label}"

    architecture = _read("workshop/architecture.vi-en.md")
    assert "EventBridge SQS DLQ" in architecture
    assert "Lambda async failure SQS destination" in architecture
    assert "InvocationsFailedToBeSentToDLQ" in architecture
    assert "DestinationDeliveryFailures" in architecture
    assert "not exactly-once" in architecture
    assert "not proof that the application recovered" in architecture


def test_state_design_uses_versioned_private_s3_and_native_lockfile_without_migration_claim() -> None:
    design = _read("docs/planning/terraform-state-backend.md").lower()
    assert "s3 backend" in design
    assert "versioning" in design
    assert "public access block" in design
    assert "use_lockfile = true" in design
    assert "1.10 or newer" in design
    assert "not executed" in design
    assert "approval" in design


def test_completion_tracker_retains_owner_and_external_review_gates() -> None:
    tracker = _read("docs/planning/end-to-end-completion-tracker.md").lower()
    assert "phase a to g" in tracker and "g-02" in tracker
    assert "not verified" in tracker
    assert "pending owner approval" in tracker
    assert "fcaj" in tracker


def test_backend_bootstrap_is_versioned_private_and_protected() -> None:
    bootstrap = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (REPO_ROOT / "terraform" / "bootstrap").glob("*.tf")
    )
    assert 'resource "aws_s3_bucket_versioning"' in bootstrap
    assert 'resource "aws_s3_bucket_public_access_block"' in bootstrap
    assert 'resource "aws_s3_bucket_server_side_encryption_configuration"' in bootstrap
    assert "prevent_destroy = true" in bootstrap
    assert "force_destroy = false" in bootstrap
    assert '"aws:SecureTransport" = "false"' in bootstrap
    assert "dynamodb_table" not in bootstrap


def test_live_deployment_guide_is_gated_on_approved_remote_state() -> None:
    deployment = _read("workshop/deployment.md").lower()
    assert "not authorized" in deployment
    assert "terraform >= 1.10" in deployment or "terraform version >= 1.10" in deployment
    assert "do not run `terraform init`" in deployment
    assert "owner approves the account" in deployment
