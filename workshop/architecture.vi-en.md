# Architecture Diagram Source — Việt / English

**Status:** Diagram source derived from current Terraform/Python only; no stack is deployed. This is a logical AWS service diagram draft, not an AWS-certified visual or live-account evidence.  
**Trạng thái:** Sơ đồ dựng từ Terraform/Python hiện tại; stack chưa triển khai. Đây là bản nháp logic, không phải hình AWS Architecture Diagram đã nghiệm thu hay bằng chứng môi trường thật.

```mermaid
flowchart LR
  subgraph Account["AWS account / Region — owner selection pending; not deployed"]
    subgraph Demo["Failure-detection boundary / Ranh giới phát hiện lỗi"]
      Invoke["Authorized test invoke / Lời gọi test được duyệt"] --> DemoFn["Demo Lambda — intentional env typo / Lambda demo — typo có chủ đích"]
      DemoFn --> DemoLogs["CloudWatch Logs — demo group"]
      DemoFn --> ErrorMetric["AWS Lambda Errors metric"]
      ErrorMetric --> DemoAlarm["CloudWatch Alarm — ALARM"]
    end

    subgraph Control["Event and control plane / Event và control plane"]
      DemoAlarm -->|"Alarm state event"| Rule["EventBridge rule — exact alarm + ALARM"]
      Rule -->|"Target invoke"| Orchestrator["Orchestrator Lambda — diagnosis and PR proposal only"]
      Rule -.->|"Target delivery failure"| DLQ["Encrypted EventBridge SQS DLQ — manual reconciliation"]
      Rule -.->|"Failed to write to EventBridge DLQ"| EBDeliveryFailureAlarm["CloudWatch: InvocationsFailedToBeSentToDLQ"]
      Orchestrator -.->|"Async handler failure after retry/age exhaustion"| AsyncDLQ["Encrypted Lambda async failure SQS destination — manual reconciliation"]
      Orchestrator -.->|"Failed to write async destination"| LambdaDeliveryFailureAlarm["CloudWatch: DestinationDeliveryFailures"]
      Orchestrator -->|"Conditional lease + PR-intent marker"| Dynamo["DynamoDB coordination table — SSE, TTL, prevent_destroy"]
      Dynamo -->|"Lease/marker state"| Orchestrator
      Orchestrator -->|"Bounded FilterLogEvents"| DemoLogs
      Orchestrator --> OrchLogs["CloudWatch Logs — orchestrator group"]
      OpsAlarms["7 operational CloudWatch alarms"] --> OpsSNS["SNS operations topic / email subscription"]
      Budget["AWS Budget — alerting only, not a hard cap"] --> BudgetEmail["Budget email notification"]
      Orchestrator -->|"GetParameter — value not logged"| SSM["SSM SecureString reference — external provisioning"]
      Orchestrator -->|"Converse / InvokeModel"| Bedrock["Amazon Bedrock — approved model pending"]
      ProposedState["Proposed S3 Terraform state bucket — bootstrap only; not created"]
    end
  end

  subgraph External["External trust boundary / Ranh giới tin cậy bên ngoài AWS account"]
    GitHub["GitHub API / isolated test repository pending"]
    Reviewer["Human repository reviewer"]
  end

  Orchestrator -->|"Read allowlisted source; create branch and commit"| GitHub
  GitHub -->|"Create remediation Pull Request"| PR["PR requires human review"]
  PR --> Reviewer
```

## Flow legend / Chú giải luồng

- **Event flow / Luồng sự kiện:** Demo error → CloudWatch Errors metric/alarm → EventBridge rule → asynchronous Orchestrator Lambda invoke. EventBridge target-delivery failure routes to its SQS DLQ. A handler exception (including lease contention) is returned as an invocation failure; Lambda async retry policy is configured for up to 2 retries and up to 1 hour event age, then routes exhausted events to a separate SQS on-failure destination. Separate CloudWatch alarms cover queue depth and service-side failures to write to either destination. Neither queue has an automated consumer/replay; each requires manual reconciliation. Both are source-defined and not deployed or live-verified.
- **Data flow / Luồng dữ liệu:** Orchestrator retrieves bounded demo logs and allowlisted GitHub source, applies known-pattern redaction, requests a Bedrock structured proposal, validates schema/patch, then writes a branch/commit/PR to GitHub.
- **Control flow / Luồng điều khiển:** DynamoDB conditional lease serializes a given incident within its lease assumptions; durable `pr_create_pending` marker makes ambiguous PR creation fail closed for manual reconciliation. It is not a transaction with GitHub and is not exactly-once.
- **Trust boundaries / Ranh giới tin cậy:** Target AWS account/Region is unselected; GitHub is external; model output and repository/log contents are untrusted; human repository review is a required process boundary but is not enforced by AWS Terraform.
- **State backend / Backend state:** Dashed S3 node is only a proposed Terraform management backend/bootstrap. It is not provisioned and is not in the application runtime flow.

## Explicit non-claims / Những điều không được suy diễn

- A PR is a recovery **proposal**, not proof that the application recovered.
- No auto-merge, Terraform apply, production deployment, post-remediation health check, automatic DLQ replay or human review enforcement exists in this implementation. Lambda retry/destination behavior and delivery permissions are configured in source but not verified live.
- No VPC, NAT Gateway, API Gateway, application S3 bucket, Step Functions, or deployed state bucket is defined as part of the current runtime architecture.
- All resources shown are source-defined or proposed; no live AWS evidence is represented.
