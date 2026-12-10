# AWS Self-Healing — Post-Deployment Verification Runbook

**Execution status:** Prepared for an authorized operator. No AWS, Bedrock or GitHub service calls were made during offline finalization. Every live command below must be run only in the approved account/Region and recorded with redacted output.

## 1. Confirm account, Region and outputs

```powershell
aws sts get-caller-identity
aws configure get region
terraform -chdir=terraform output
```

Compare account ID, Region, function names, coordination table, EventBridge DLQ ARN, alarm topic, budget and SSM parameter path with the approved deployment record. Do not publish account IDs, state, tokens or unredacted environment values in public reports.

## 2. Verify resource/configuration existence

```powershell
aws lambda get-function-configuration --function-name '<project>-orchestrator' --query '{State:State,Runtime:Runtime,Handler:Handler,Architectures:Architectures,Timeout:Timeout,Memory:MemorySize,LastUpdateStatus:LastUpdateStatus}'
aws dynamodb describe-table --table-name '<project>-incident-coordination' --query 'Table.{Status:TableStatus,Key:KeySchema,Encryption:SSEDescription.Status,Billing:BillingModeSummary.BillingMode}'
aws dynamodb describe-time-to-live --table-name '<project>-incident-coordination'
aws cloudwatch describe-alarms --alarm-names '<project>-orchestrator-errors' '<project>-eventbridge-failed-invocations' '<project>-eventbridge-dlq-messages' '<project>-coordination-throttles'
aws sqs get-queue-attributes --queue-url '<orchestrator-dlq-url>' --attribute-names SqsManagedSseEnabled MessageRetentionPeriod
aws budgets describe-budgets --account-id '<approved-account-id>' --query 'Budgets[?BudgetName==`<project>-monthly-cost`].{Name:BudgetName,Limit:BudgetLimit,TimeUnit:TimeUnit}'
```

Check Lambda configuration only for names, not values of any future secret environment variable. Confirm SNS email subscription from the console or SNS API shows `Confirmed`; never assume the initial email subscription is active.

Verify the EventBridge target and invoke permission are scoped to the intended rule. Check Lambda log groups have approved retention and CloudWatch alarms route to the approved SNS topic. Confirm budget limit and alert recipient against the owner approval.

## 3. Verify IAM and model access

- Review deployed role policies and effective permissions against the Terraform policy: Demo has logging only; Orchestrator has logging, target log reads, exact SSM parameter read, exact coordination table item actions (`GetItem`, `PutItem`, `UpdateItem`, `DeleteItem`), and exact direct Bedrock model invoke ARN(s).
- Confirm there are no deployment/admin permissions on either Lambda execution role and no wildcard model resource.
- Verify the intended direct Bedrock model is enabled in this account/Region and quota is sufficient. Use only a separately approved synthetic `bedrock-runtime:Converse` smoke test with a low token cap; record latency/model ID/status, not sensitive input or credentials. Nova Pro is not an automatic fallback.
- Verify SSM parameter presence/rotation metadata without printing or copying the decrypted token. Use an approved secret-handling procedure; revoke the token immediately if exposed.

## 4. Controlled Lambda/GitHub smoke test

Do not use a production alarm as a smoke test unless explicitly approved. Use a dedicated test alarm and repository/branch whose allowed files and reviewers are approved. A test can create a branch and human-review PR; there is no automatic merge/apply/deploy. Capture the incident ID, correlation ID, Lambda result status, PR URL/number and timestamps, with all tokens and log evidence redacted.

Test outcomes:

- Existing matching open PR → `duplicate` after validating repository, deterministic head/base, current head SHA and state.
- Existing closed PR → `closed_pr`; merged PR → `merged_pr`; neither is reopened or replaced.
- Lease collision → `in_progress` and no second workflow side effects.
- PR create response ambiguous and PR found on reconciliation → existing open/closed/merged status; no second create.
- PR create response ambiguous and no PR can yet be verified → `manual_recovery_required`; persistent `pr_create_pending` marker remains without TTL, and no automated second create is allowed.
- Coordination store unavailable or lease ownership lost → fail closed before the next GitHub write.

A successful run proves only this test path; it is not a proof of exactly-once processing or complete model safety.

## 5. Monitoring and incident response

Inspect these metrics/logs after the controlled event:

- Orchestrator Lambda `Errors`, `Throttles`, `Duration` and structured stage logs.
- EventBridge `FailedInvocations` for the intended rule and SQS DLQ visible-message count.
- DynamoDB `ThrottledRequests`, table status, TTL configuration and consumed capacity.
- CloudWatch alarm state and SNS delivery; verify the actual notification arrived.
- AWS Budget actual/forecast notifications and Cost Explorer after charges have had time to post.

For any EventBridge DLQ message, inspect the sanitized event metadata and delivery failure, verify whether the incident has already been processed in DynamoDB and GitHub, and follow the owner-approved recovery procedure. Never replay blindly or treat delivery to the DLQ as proof that no side effect occurred.

For `manual_recovery_required`, inspect the exact repository and deterministic head/base in GitHub UI. Look for open, closed-unmerged or merged PRs and compare repository, branch, current SHA, PR state and intended commit contents. An absent list result immediately after timeout is not proof the server did not apply the create. Wait for API visibility, then follow owner-approved disposition; never delete the marker just to retry.

The PR-create marker intentionally has no TTL. After confirmed open/closed/merged state, a retry can reconcile and clear the marker. If no PR is visible, keep the marker and escalate to a repository maintainer; only after the request is known to have settled and absence is independently confirmed may an authorized operator perform documented manual recovery. Preserve the record and audit trail.

For `in_progress`, do not delete a live record. Confirm whether the current lease interval (Lambda timeout + 60 seconds) has elapsed, inspect failures, and let a redelivery reacquire conditionally. DynamoDB TTL is cleanup only and not lock correctness.

## 6. Rollback and post-checks

If smoke test fails or creates an unexpected PR:

1. Stop further synthetic events and disable the dedicated test trigger through the approved AWS console/change process.
2. Do not merge, close, reopen or delete the branch automatically. Ask the repository owner to review the PR and branch state.
3. Preserve CloudWatch logs, DynamoDB incident marker, plan/apply record and sanitized event metadata.
4. Restore the last reviewed application/Terraform revision through a separate change and plan; preserve DynamoDB state until every pending marker and workflow is dispositioned.
5. Revoke any exposed/unused test token and confirm rotation.
6. Recheck CloudWatch alarms, SNS confirmation, budget notifications and event delivery before re-enabling.

No Terraform `destroy`, secret deletion, marker deletion, GitHub mutation or rollback is authorized by this document.
