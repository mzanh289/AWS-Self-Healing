resource "aws_lambda_function" "demo" {
  function_name    = local.demo_function_name
  description      = "Demo Lambda with intentional environment variable typo for self-healing workshop MVP."
  role             = aws_iam_role.demo_lambda.arn
  runtime          = "python3.12"
  handler          = "handler.handler"
  architectures    = ["x86_64"]
  filename         = data.archive_file.demo_lambda.output_path
  source_code_hash = data.archive_file.demo_lambda.output_base64sha256
  memory_size      = var.demo_lambda_memory_size
  timeout          = var.demo_lambda_timeout

  # Intentional fault injection for the workshop MVP:
  # handler.py reads REQUIRED_BUCKET, while Terraform configures REQUIRED_BUKET.
  environment {
    variables = {
      REQUIRED_BUKET = "self-healing-demo"
    }
  }

  depends_on = [
    aws_cloudwatch_log_group.demo,
    aws_iam_role_policy.demo_lambda,
  ]
}
