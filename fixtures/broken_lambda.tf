resource "aws_lambda_function" "demo" {
  function_name    = local.demo_function_name
  role             = aws_iam_role.demo_lambda.arn
  handler          = "handler.handler"
  runtime          = "python3.12"
  filename         = data.archive_file.demo_lambda.output_path
  source_code_hash = data.archive_file.demo_lambda.output_base64sha256
  memory_size      = var.demo_lambda_memory_size
  timeout          = var.demo_lambda_timeout

  environment {
    variables = {
      REQUIRED_BUKET = "self-healing-demo"
    }
  }
}
