variable "project_name" {
  description = "Short project identifier used as a prefix for all AWS resources."
  type        = string
  default     = "aws-self-healing-agent"

  validation {
    condition     = can(regex("^[a-z0-9-]+$", var.project_name)) && length(var.project_name) >= 3 && length(var.project_name) <= 32
    error_message = "project_name must be 3 to 32 characters and contain only lowercase letters, numbers, and hyphens."
  }
}

variable "aws_region" {
  description = "Target AWS region where all MVP resources are deployed."
  type        = string
  default     = "us-east-1"

  validation {
    condition     = length(trimspace(var.aws_region)) > 0
    error_message = "aws_region must not be empty."
  }
}

variable "github_owner" {
  description = "GitHub repository owner (user or organization) where PRs are opened."
  type        = string

  validation {
    condition     = length(trimspace(var.github_owner)) > 0
    error_message = "github_owner must not be empty."
  }
}

variable "github_repository" {
  description = "GitHub repository name where incident remediation PRs are opened."
  type        = string

  validation {
    condition     = length(trimspace(var.github_repository)) > 0
    error_message = "github_repository must not be empty."
  }
}

variable "github_base_branch" {
  description = "Target base branch on GitHub for remediation Pull Requests."
  type        = string
  default     = "main"

  validation {
    condition     = length(trimspace(var.github_base_branch)) > 0
    error_message = "github_base_branch must not be empty."
  }
}

variable "github_token_parameter_name" {
  description = "SSM Parameter Store SecureString name holding the GitHub personal access token."
  type        = string
  default     = "/aws-self-healing-agent/github-token"

  validation {
    condition     = startswith(var.github_token_parameter_name, "/") && length(var.github_token_parameter_name) > 1
    error_message = "github_token_parameter_name must start with '/' and include a parameter name."
  }
}

variable "bedrock_model_id" {
  description = "Direct Amazon Bedrock foundation model ID. Use Nova Lite by default; select Nova Pro only when its optional IAM fallback permission is enabled."
  type        = string
  default     = "amazon.nova-lite-v1:0"

  validation {
    condition     = contains(["amazon.nova-lite-v1:0", "amazon.nova-pro-v1:0"], trimspace(var.bedrock_model_id))
    error_message = "bedrock_model_id must be amazon.nova-lite-v1:0 or amazon.nova-pro-v1:0."
  }
}

variable "enable_nova_pro_fallback" {
  description = "Grant the Orchestrator the exact Nova Pro model ARN for a deliberate manual model switch. This does not enable automatic fallback."
  type        = bool
  default     = false
}

variable "operations_email" {
  description = "Owner-approved email endpoint for operational CloudWatch alarms and AWS Budgets notifications."
  type        = string

  validation {
    condition     = can(regex("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$", var.operations_email))
    error_message = "operations_email must be a valid email address for deployment notifications."
  }
}

variable "monthly_budget_limit_usd" {
  description = "Owner-approved monthly AWS cost budget in USD; no default is provided to avoid assuming a cost boundary."
  type        = number

  validation {
    condition     = var.monthly_budget_limit_usd > 0
    error_message = "monthly_budget_limit_usd must be greater than zero."
  }
}

variable "log_retention_days" {
  description = "Retention period in days for CloudWatch Log Groups."
  type        = number
  default     = 7

  validation {
    condition     = contains([1, 3, 5, 7, 14, 30], var.log_retention_days)
    error_message = "log_retention_days must be one of: 1, 3, 5, 7, 14, 30."
  }
}

variable "demo_lambda_memory_size" {
  description = "Memory allocation in MB for the Demo Lambda function."
  type        = number
  default     = 128

  validation {
    condition     = var.demo_lambda_memory_size >= 128 && var.demo_lambda_memory_size <= 10240 && floor(var.demo_lambda_memory_size) == var.demo_lambda_memory_size
    error_message = "demo_lambda_memory_size must be a whole number from 128 through 10240 MB."
  }
}

variable "demo_lambda_timeout" {
  description = "Execution timeout in seconds for the Demo Lambda function."
  type        = number
  default     = 10

  validation {
    condition     = var.demo_lambda_timeout >= 1 && var.demo_lambda_timeout <= 900 && floor(var.demo_lambda_timeout) == var.demo_lambda_timeout
    error_message = "demo_lambda_timeout must be a whole number from 1 through 900 seconds."
  }
}

variable "orchestrator_lambda_memory_size" {
  description = "Memory allocation in MB for the Orchestrator Lambda function."
  type        = number
  default     = 256

  validation {
    condition     = var.orchestrator_lambda_memory_size >= 128 && var.orchestrator_lambda_memory_size <= 10240 && floor(var.orchestrator_lambda_memory_size) == var.orchestrator_lambda_memory_size
    error_message = "orchestrator_lambda_memory_size must be a whole number from 128 through 10240 MB."
  }
}

variable "orchestrator_lambda_timeout" {
  description = "Execution timeout in seconds for the Orchestrator Lambda function."
  type        = number
  default     = 120

  validation {
    condition     = var.orchestrator_lambda_timeout >= 10 && var.orchestrator_lambda_timeout <= 900 && floor(var.orchestrator_lambda_timeout) == var.orchestrator_lambda_timeout
    error_message = "orchestrator_lambda_timeout must be a whole number from 10 through 900 seconds."
  }
}

variable "log_lookback_minutes" {
  description = "Lookback window in minutes when querying Demo Lambda CloudWatch Logs."
  type        = number
  default     = 15

  validation {
    condition     = var.log_lookback_minutes >= 1 && floor(var.log_lookback_minutes) == var.log_lookback_minutes
    error_message = "log_lookback_minutes must be a whole number of at least 1."
  }
}

variable "max_log_lines" {
  description = "Maximum number of CloudWatch log lines forwarded to the model prompt."
  type        = number
  default     = 50

  validation {
    condition     = var.max_log_lines >= 1 && floor(var.max_log_lines) == var.max_log_lines
    error_message = "max_log_lines must be a whole number of at least 1."
  }
}

variable "max_input_chars" {
  description = "Maximum total character budget for the structured model prompt."
  type        = number
  default     = 12000

  validation {
    condition     = var.max_input_chars >= 1000 && floor(var.max_input_chars) == var.max_input_chars
    error_message = "max_input_chars must be a whole number of at least 1000."
  }
}

variable "max_output_tokens" {
  description = "Maximum output tokens requested from Amazon Bedrock."
  type        = number
  default     = 1500

  validation {
    condition     = var.max_output_tokens >= 128 && floor(var.max_output_tokens) == var.max_output_tokens
    error_message = "max_output_tokens must be a whole number of at least 128."
  }
}

variable "allowed_files" {
  description = "Allowlist of repository file paths the Orchestrator may read as evidence; patch validation independently restricts writes."
  type        = list(string)
  default = [
    "lambda/demo/handler.py",
    "terraform/demo_lambda.tf",
    "terraform/variables.tf",
  ]

  validation {
    condition     = length(var.allowed_files) > 0
    error_message = "allowed_files must contain at least one repository file path."
  }
}
