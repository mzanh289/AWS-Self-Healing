resource "aws_cloudwatch_event_rule" "demo_alarm" {
  name        = local.eventbridge_rule_name
  description = "Routes Demo Lambda CloudWatch Alarm transitions into ALARM state to the Orchestrator Lambda."

  event_pattern = jsonencode({
    source      = ["aws.cloudwatch"]
    detail-type = ["CloudWatch Alarm State Change"]
    detail = {
      alarmName = [aws_cloudwatch_metric_alarm.demo_errors.alarm_name]
      state = {
        value = ["ALARM"]
      }
    }
  })
}

resource "aws_sqs_queue" "orchestrator_dlq" {
  name                      = "${var.project_name}-orchestrator-eventbridge-dlq"
  message_retention_seconds = 1209600
  sqs_managed_sse_enabled   = true
  tags                      = merge(local.common_tags, { Purpose = "eventbridge-delivery-recovery" })

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_sqs_queue" "orchestrator_async_failure_dlq" {
  name                      = "${var.project_name}-orchestrator-async-failure-dlq"
  message_retention_seconds = 1209600
  sqs_managed_sse_enabled   = true
  tags                      = merge(local.common_tags, { Purpose = "lambda-async-failure-recovery" })

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_sqs_queue_policy" "orchestrator_dlq" {
  queue_url = aws_sqs_queue.orchestrator_dlq.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "AllowEventBridgeRuleToSend"
      Effect    = "Allow"
      Principal = { Service = "events.amazonaws.com" }
      Action    = "sqs:SendMessage"
      Resource  = aws_sqs_queue.orchestrator_dlq.arn
      Condition = {
        ArnEquals = {
          "aws:SourceArn" = aws_cloudwatch_event_rule.demo_alarm.arn
        }
      }
    }]
  })
}

resource "aws_cloudwatch_event_target" "orchestrator" {
  rule      = aws_cloudwatch_event_rule.demo_alarm.name
  target_id = "OrchestratorLambda"
  arn       = aws_lambda_function.orchestrator.arn

  dead_letter_config {
    arn = aws_sqs_queue.orchestrator_dlq.arn
  }

  depends_on = [aws_sqs_queue_policy.orchestrator_dlq]
}

resource "aws_lambda_permission" "allow_eventbridge" {
  statement_id  = "AllowExecutionFromEventBridge"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.orchestrator.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.demo_alarm.arn
}
