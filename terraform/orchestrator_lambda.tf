resource "aws_lambda_function_event_invoke_config" "orchestrator" {
  function_name                = aws_lambda_function.orchestrator.function_name
  maximum_event_age_in_seconds = 3600
  maximum_retry_attempts       = 2

  destination_config {
    on_failure {
      destination = aws_sqs_queue.orchestrator_async_failure_dlq.arn
    }
  }

  depends_on = [aws_iam_role_policy.orchestrator_lambda]
}

resource "aws_lambda_function" "orchestrator" {
  function_name    = local.orchestrator_function_name
  description      = "Self-healing orchestrator Lambda that collects evidence, invokes Bedrock, and opens a GitHub PR."
  role             = aws_iam_role.orchestrator_lambda.arn
  runtime          = "python3.12"
  handler          = "handler.handler"
  architectures    = ["x86_64"]
  filename         = data.archive_file.orchestrator_lambda.output_path
  source_code_hash = data.archive_file.orchestrator_lambda.output_base64sha256
  memory_size      = var.orchestrator_lambda_memory_size
  timeout          = var.orchestrator_lambda_timeout

  # Note: AWS_REGION is intentionally omitted because AWS Lambda reserves and injects it automatically.
  environment {
    variables = {
      PROJECT_NAME                = var.project_name
      TARGET_FUNCTION_NAME        = local.demo_function_name
      TARGET_LOG_GROUP_NAME       = local.demo_log_group_name
      EXPECTED_ALARM_NAME         = local.alarm_name
      GITHUB_OWNER                = var.github_owner
      GITHUB_REPOSITORY           = var.github_repository
      GITHUB_BASE_BRANCH          = var.github_base_branch
      GITHUB_TOKEN_PARAMETER_NAME = var.github_token_parameter_name
      MODEL_MODE                  = "bedrock"
      BEDROCK_MODEL_ID            = var.bedrock_model_id
      MAX_PATCH_CHARS             = "2000"
      BEDROCK_MAX_OUTPUT_TOKENS   = tostring(var.max_output_tokens)
      LOG_LOOKBACK_MINUTES        = tostring(var.log_lookback_minutes)
      MAX_LOG_LINES               = tostring(var.max_log_lines)
      MAX_INPUT_CHARS             = tostring(var.max_input_chars)
      ALLOWED_FILES               = join(",", var.allowed_files)
      COORDINATION_TABLE_NAME     = aws_dynamodb_table.incident_coordination.name
      COORDINATION_LEASE_SECONDS  = tostring(var.orchestrator_lambda_timeout + 60)
    }
  }

  lifecycle {
    precondition {
      condition     = var.bedrock_model_id != "amazon.nova-pro-v1:0" || var.enable_nova_pro_fallback
      error_message = "Nova Pro requires enable_nova_pro_fallback = true so the matching IAM permission is granted."
    }
  }

  depends_on = [
    aws_cloudwatch_log_group.orchestrator,
    aws_iam_role_policy.orchestrator_lambda,
    aws_dynamodb_table.incident_coordination,
  ]
}
