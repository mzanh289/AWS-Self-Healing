locals {
  demo_function_name         = "${var.project_name}-demo"
  orchestrator_function_name = "${var.project_name}-orchestrator"

  demo_log_group_name         = "/aws/lambda/${local.demo_function_name}"
  orchestrator_log_group_name = "/aws/lambda/${local.orchestrator_function_name}"

  alarm_name              = "${var.project_name}-demo-errors"
  coordination_table_name = "${var.project_name}-incident-coordination"
  eventbridge_rule_name   = "${var.project_name}-demo-alarm-rule"

  ssm_parameter_arn = "arn:${data.aws_partition.current.partition}:ssm:${var.aws_region}:${data.aws_caller_identity.current.account_id}:parameter/${trimprefix(var.github_token_parameter_name, "/")}"

  bedrock_model_arns = concat(
    ["arn:${data.aws_partition.current.partition}:bedrock:${var.aws_region}::foundation-model/amazon.nova-lite-v1:0"],
    var.enable_nova_pro_fallback ? ["arn:${data.aws_partition.current.partition}:bedrock:${var.aws_region}::foundation-model/amazon.nova-pro-v1:0"] : [],
  )

  lambda_package_excludes = [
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
  ]

  common_tags = {
    Project   = var.project_name
    ManagedBy = "terraform"
    Purpose   = "self-healing-mvp"
  }
}
