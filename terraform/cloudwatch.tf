resource "aws_cloudwatch_log_group" "demo" {
  name              = local.demo_log_group_name
  retention_in_days = var.log_retention_days
}

resource "aws_cloudwatch_log_group" "orchestrator" {
  name              = local.orchestrator_log_group_name
  retention_in_days = var.log_retention_days
}

resource "aws_cloudwatch_metric_alarm" "demo_errors" {
  alarm_name          = local.alarm_name
  alarm_description   = "Triggers when the Demo Lambda records at least one invocation error."
  namespace           = "AWS/Lambda"
  metric_name         = "Errors"
  statistic           = "Sum"
  period              = 60
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"

  dimensions = {
    FunctionName = aws_lambda_function.demo.function_name
  }
}
