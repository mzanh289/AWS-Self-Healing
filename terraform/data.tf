data "aws_caller_identity" "current" {}

data "aws_partition" "current" {}

data "aws_iam_policy_document" "lambda_assume_role" {
  statement {
    effect = "Allow"

    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }

    actions = ["sts:AssumeRole"]
  }
}

data "archive_file" "demo_lambda" {
  type        = "zip"
  source_dir  = "${path.module}/../lambda/demo"
  output_path = "${path.module}/.builds/phase-l/demo_lambda.zip"
  excludes    = local.lambda_package_excludes
}

data "archive_file" "orchestrator_lambda" {
  type        = "zip"
  source_dir  = "${path.module}/../lambda/orchestrator"
  output_path = "${path.module}/.builds/phase-l/orchestrator_lambda.zip"
  excludes    = local.lambda_package_excludes
}
