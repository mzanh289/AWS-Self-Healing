resource "aws_sns_topic" "operations" {
  name = "${var.project_name}-operations-alerts"
  tags = local.common_tags
}

resource "aws_sns_topic_subscription" "operations_email" {
  topic_arn = aws_sns_topic.operations.arn
  protocol  = "email"
  endpoint  = var.operations_email
}

resource "aws_budgets_budget" "monthly_cost" {
  name         = "${var.project_name}-monthly-cost"
  budget_type  = "COST"
  limit_amount = tostring(var.monthly_budget_limit_usd)
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 80
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = [var.operations_email]
  }

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 100
    threshold_type             = "PERCENTAGE"
    notification_type          = "FORECASTED"
    subscriber_email_addresses = [var.operations_email]
  }
}

resource "aws_cloudwatch_metric_alarm" "orchestrator_errors" {
  alarm_name          = "${var.project_name}-orchestrator-errors"
  alarm_description   = "Orchestrator Lambda reported one or more invocation errors."
  namespace           = "AWS/Lambda"
  metric_name         = "Errors"
  statistic           = "Sum"
  period              = 60
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.operations.arn]

  dimensions = {
    FunctionName = aws_lambda_function.orchestrator.function_name
  }

  tags = local.common_tags
}

resource "aws_cloudwatch_metric_alarm" "eventbridge_failed_invocations" {
  alarm_name          = "${var.project_name}-eventbridge-failed-invocations"
  alarm_description   = "EventBridge failed to invoke the Orchestrator target."
  namespace           = "AWS/Events"
  metric_name         = "FailedInvocations"
  statistic           = "Sum"
  period              = 60
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.operations.arn]

  dimensions = {
    RuleName = local.eventbridge_rule_name
  }

  tags = local.common_tags
}

resource "aws_cloudwatch_metric_alarm" "eventbridge_dlq_delivery_failures" {
  alarm_name          = "${var.project_name}-eventbridge-dlq-delivery-failures"
  alarm_description   = "EventBridge failed to write a failed target invocation to its configured SQS DLQ; the event may not be durably recoverable there."
  namespace           = "AWS/Events"
  metric_name         = "InvocationsFailedToBeSentToDLQ"
  statistic           = "Sum"
  period              = 60
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.operations.arn]

  dimensions = {
    RuleName = local.eventbridge_rule_name
  }

  tags = local.common_tags
}

resource "aws_cloudwatch_metric_alarm" "eventbridge_dlq_messages" {
  alarm_name          = "${var.project_name}-eventbridge-dlq-messages"
  alarm_description   = "One or more Orchestrator invocation events were moved to the EventBridge dead-letter queue. Manual inspection and replay are required."
  namespace           = "AWS/SQS"
  metric_name         = "ApproximateNumberOfMessagesVisible"
  statistic           = "Maximum"
  period              = 60
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.operations.arn]

  dimensions = {
    QueueName = aws_sqs_queue.orchestrator_dlq.name
  }

  tags = local.common_tags
}

resource "aws_cloudwatch_metric_alarm" "orchestrator_async_failures" {
  alarm_name          = "${var.project_name}-orchestrator-async-failures"
  alarm_description   = "One or more Orchestrator asynchronous invocations exhausted retries and were sent to the Lambda failure destination."
  namespace           = "AWS/SQS"
  metric_name         = "ApproximateNumberOfMessagesVisible"
  statistic           = "Maximum"
  period              = 60
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.operations.arn]

  dimensions = {
    QueueName = aws_sqs_queue.orchestrator_async_failure_dlq.name
  }

  tags = local.common_tags
}

resource "aws_cloudwatch_metric_alarm" "lambda_destination_delivery_failures" {
  alarm_name          = "${var.project_name}-lambda-destination-delivery-failures"
  alarm_description   = "Lambda failed to deliver an asynchronous invocation failure record to its configured SQS destination; inspect logs and Lambda destination delivery metrics."
  namespace           = "AWS/Lambda"
  metric_name         = "DestinationDeliveryFailures"
  statistic           = "Sum"
  period              = 60
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.operations.arn]

  dimensions = {
    FunctionName = aws_lambda_function.orchestrator.function_name
  }

  tags = local.common_tags
}

resource "aws_cloudwatch_metric_alarm" "coordination_throttles" {
  alarm_name          = "${var.project_name}-coordination-throttles"
  alarm_description   = "DynamoDB throttled one or more Orchestrator coordination requests."
  namespace           = "AWS/DynamoDB"
  metric_name         = "ThrottledRequests"
  statistic           = "Sum"
  period              = 60
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.operations.arn]

  dimensions = {
    TableName = aws_dynamodb_table.incident_coordination.name
  }

  tags = local.common_tags
}
