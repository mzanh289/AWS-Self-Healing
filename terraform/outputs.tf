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

output "eventbridge_dlq_arn" {
  description = "Encrypted EventBridge target DLQ for failed Orchestrator deliveries; inspect and replay through the approved recovery runbook."
  value       = aws_sqs_queue.orchestrator_dlq.arn
}

output "orchestrator_async_failure_dlq_arn" {
  description = "Encrypted Lambda asynchronous failure destination for handler events that exhaust retry/age limits; inspect and reconcile before any replay."
  value       = aws_sqs_queue.orchestrator_async_failure_dlq.arn
}

output "operations_alert_topic_arn" {
  description = "SNS topic ARN used for CloudWatch operational alarms. Confirm the email subscription after deployment."
  value       = aws_sns_topic.operations.arn
}

output "monthly_budget_name" {
  description = "Owner-approved monthly AWS cost budget name."
  value       = aws_budgets_budget.monthly_cost.name
}

output "coordination_table_name" {
  description = "DynamoDB table used for per-incident orchestration leases and ambiguous PR-create markers."
  value       = aws_dynamodb_table.incident_coordination.name
}

output "github_token_parameter_name" {
  description = "Configured out-of-band SSM Parameter Store path for the GitHub token (secret value omitted)."
  value       = var.github_token_parameter_name
}
