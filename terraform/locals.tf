locals {
  demo_function_name         = "${var.project_name}-demo"
  orchestrator_function_name = "${var.project_name}-orchestrator"

  demo_log_group_name         = "/aws/lambda/${local.demo_function_name}"
  orchestrator_log_group_name = "/aws/lambda/${local.orchestrator_function_name}"

  alarm_name            = "${var.project_name}-demo-errors"
  eventbridge_rule_name = "${var.project_name}-demo-alarm-rule"

  ssm_parameter_arn = "arn:${data.aws_partition.current.partition}:ssm:${var.aws_region}:${data.aws_caller_identity.current.account_id}:parameter/${trimprefix(var.github_token_parameter_name, "/")}"

  bedrock_model_arns = concat(
    ["arn:${data.aws_partition.current.partition}:bedrock:${var.aws_region}::foundation-model/amazon.nova-lite-v1:0"],
    var.enable_nova_pro_fallback ? ["arn:${data.aws_partition.current.partition}:bedrock:${var.aws_region}::foundation-model/amazon.nova-pro-v1:0"] : [],
  )

  common_tags = {
    Project   = var.project_name
    ManagedBy = "terraform"
    Purpose   = "self-healing-mvp"
  }
}
