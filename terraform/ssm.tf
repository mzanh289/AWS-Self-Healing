resource "aws_ssm_parameter" "github_token" {
  name        = var.github_token_parameter_name
  description = "Placeholder parameter for the GitHub token used by the self-healing orchestrator. Replace manually after apply."
  type        = "SecureString"
  value       = "INITIALIZE_MANUALLY"

  lifecycle {
    ignore_changes = [value]
  }
}
