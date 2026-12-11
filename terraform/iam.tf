resource "aws_iam_role" "demo_lambda" {
  name               = "${local.demo_function_name}-role"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json
}

resource "aws_iam_role_policy" "demo_lambda" {
  name = "${local.demo_function_name}-logs-policy"
  role = aws_iam_role.demo_lambda.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "AllowDemoLambdaLogging"
        Effect = "Allow"
        Action = [
          "logs:CreateLogStream",
          "logs:PutLogEvents",
        ]
        Resource = [
          "${aws_cloudwatch_log_group.demo.arn}:*",
        ]
      },
    ]
  })
}

resource "aws_iam_role" "orchestrator_lambda" {
  name               = "${local.orchestrator_function_name}-role"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json
}

resource "aws_iam_role_policy" "orchestrator_lambda" {
  name = "${local.orchestrator_function_name}-least-privilege"
  role = aws_iam_role.orchestrator_lambda.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "AllowOrchestratorLogging"
        Effect = "Allow"
        Action = [
          "logs:CreateLogStream",
          "logs:PutLogEvents",
        ]
        Resource = [
          "${aws_cloudwatch_log_group.orchestrator.arn}:*",
        ]
      },
      {
        Sid    = "AllowReadDemoLambdaLogs"
        Effect = "Allow"
        Action = [
          "logs:FilterLogEvents",
        ]
        Resource = [
          aws_cloudwatch_log_group.demo.arn,
          "${aws_cloudwatch_log_group.demo.arn}:*",
        ]
      },
      {
        Sid    = "AllowReadGitHubTokenParameter"
        Effect = "Allow"
        Action = [
          "ssm:GetParameter",
        ]
        Resource = [
          local.ssm_parameter_arn,
        ]
      },
      {
        Sid    = "AllowIncidentCoordinationLeases"
        Effect = "Allow"
        Action = [
          "dynamodb:GetItem",
          "dynamodb:PutItem",
          "dynamodb:DeleteItem",
          "dynamodb:UpdateItem",
        ]
        Resource = aws_dynamodb_table.incident_coordination.arn
      },
      {
        Sid      = "AllowSendAsyncFailureRecords"
        Effect   = "Allow"
        Action   = ["sqs:SendMessage"]
        Resource = aws_sqs_queue.orchestrator_async_failure_dlq.arn
      },
      {
        Sid    = "AllowInvokeBedrockModel"
        Effect = "Allow"
        Action = [
          "bedrock:InvokeModel",
        ]
        Resource = local.bedrock_model_arns
      },
    ]
  })
}
