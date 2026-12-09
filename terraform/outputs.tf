output "demo_lambda_name" {
  description = "Name of the Demo Lambda function."
  value       = aws_lambda_function.demo.function_name
}

output "demo_lambda_arn" {
  description = "ARN of the Demo Lambda function."
  value       = aws_lambda_function.demo.arn
}

output "demo_log_group_name" {
  description = "CloudWatch Log Group name for the Demo Lambda."
  value       = aws_cloudwatch_log_group.demo.name
}

output "orchestrator_lambda_name" {
  description = "Name of the Orchestrator Lambda function."
  value       = aws_lambda_function.orchestrator.function_name
}

output "orchestrator_lambda_arn" {
  description = "ARN of the Orchestrator Lambda function."
  value       = aws_lambda_function.orchestrator.arn
}

output "orchestrator_log_group_name" {
  description = "CloudWatch Log Group name for the Orchestrator Lambda."
  value       = aws_cloudwatch_log_group.orchestrator.name
}

output "cloudwatch_alarm_name" {
  description = "Name of the CloudWatch Alarm monitoring Demo Lambda errors."
  value       = aws_cloudwatch_metric_alarm.demo_errors.alarm_name
}

output "cloudwatch_alarm_arn" {
  description = "ARN of the CloudWatch Alarm monitoring Demo Lambda errors."
  value       = aws_cloudwatch_metric_alarm.demo_errors.arn
}

output "eventbridge_rule_name" {
  description = "Name of the EventBridge rule routing the Demo alarm to the Orchestrator."
  value       = aws_cloudwatch_event_rule.demo_alarm.name
}

output "eventbridge_rule_arn" {
  description = "ARN of the EventBridge rule routing the Demo alarm to the Orchestrator."
  value       = aws_cloudwatch_event_rule.demo_alarm.arn
}

output "github_token_parameter_name" {
  description = "Configured out-of-band SSM Parameter Store path for the GitHub token (secret value omitted)."
  value       = var.github_token_parameter_name
}
