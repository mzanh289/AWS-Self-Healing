# Bedrock and Runtime IAM Permission Matrix — AWS Self-Healing

**Status:** Least-privilege target for R0 implementation. This document is a policy design, not an applied/authorized policy. Account ID, partition and deployment region are placeholders until the owner confirms them. No AWS policy simulator or API was used.

## 1. Model/Routing Basis

Preferred: Amazon Nova Lite v1 direct regional invocation in `us-east-1`, `modelId=amazon.nova-lite-v1:0`, using Python `bedrock-runtime` `Converse`. No inference profile and no cross-Region route are selected.

Manual fallback: Amazon Nova Pro v1 direct regional invocation, `modelId=amazon.nova-pro-v1:0`. Do not include its ARN in the deployed policy until the owner explicitly enables the fallback. No automated model failover exists.

References: [Nova Lite model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-nova-lite.html), [Nova Pro model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-nova-pro.html), [Bedrock inference IAM prerequisites](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-prereq.html), [service authorization actions/resources](https://docs.aws.amazon.com/service-authorization/latest/reference/list_amazonbedrock.html).

## 2. Role-by-Role Permission Matrix

ARN templates use `${partition}` from `aws_partition`, `${account_id}` from the deployment account and `${region}` from the selected deployment region. Values are templates, not observed account identifiers.

| Principal | Service / IAM action | Resource ARN | Purpose / code path | Region/routing condition | Scope and excess-permission risk |
|---|---|---|---|---|---|
| Demo Lambda execution role | CloudWatch Logs: `logs:CreateLogStream`, `logs:PutLogEvents` | `arn:${partition}:logs:${region}:${account_id}:log-group:/aws/lambda/${project_name}-demo:*` | Emit Demo Lambda runtime logs | Same region as Demo function | Exact log group/streams. No `logs:CreateLogGroup`; Terraform pre-creates group. Broad `logs:*` could read/delete unrelated logs. |
| Orchestrator Lambda execution role | CloudWatch Logs: `logs:CreateLogStream`, `logs:PutLogEvents` | `arn:${partition}:logs:${region}:${account_id}:log-group:/aws/lambda/${project_name}-orchestrator:*` | Emit structured stage logs | Same region as Orchestrator | Exact own log group/streams. No read/delete permissions on its log group. |
| Orchestrator Lambda execution role | CloudWatch Logs: `logs:FilterLogEvents` | `arn:${partition}:logs:${region}:${account_id}:log-group:/aws/lambda/${project_name}-demo` and `arn:${partition}:logs:${region}:${account_id}:log-group:/aws/lambda/${project_name}-demo:*` | `evidence.fetch_recent_logs()` queries bounded Demo log events | Same region as log group and Lambda | Exact Demo log group only. Broad `logs:*` or account-wide log resources expose unrelated logs. Current Terraform declares both group ARN and stream ARN form; retain provider-compatible resource forms and check policy validation. |
| Orchestrator Lambda execution role | SSM: `ssm:GetParameter` | `arn:${partition}:ssm:${region}:${account_id}:parameter/${parameter_path_without_leading_slash}` | `load_github_token()` calls `GetParameter(WithDecryption=True)` | Parameter and Lambda in same region | Exact one parameter. Do not grant `GetParametersByPath`, `GetParameterHistory`, write/delete or `ssm:*`. If a customer KMS key is chosen, a separate exact `kms:Decrypt` grant may be required; current design assumes AWS-managed `aws/ssm` key. |
| Orchestrator Lambda execution role | Bedrock Runtime: `bedrock:InvokeModel` | Primary only: `arn:${partition}:bedrock:${region}::foundation-model/amazon.nova-lite-v1:0` | Current `BedrockModelClient` calls `client.converse(modelId=..., ...)`; Converse non-streaming authorization uses model invocation permission | Direct regional ID. Target region must equal chosen deployment region; recommended `us-east-1` | Exact foundation model only. Do not include inference-profile ARN for direct invocation. No `bedrock:InvokeModelWithResponseStream` because source does not call streaming. |
| Orchestrator Lambda execution role (optional fallback) | Bedrock Runtime: `bedrock:InvokeModel` | `arn:${partition}:bedrock:${region}::foundation-model/amazon.nova-pro-v1:0` | Manual operator configuration switch to Nova Pro | Same direct region; only after explicit fallback enablement | Do not include unless fallback is enabled. It is one additional exact model, never a family wildcard. |
| Orchestrator Lambda execution role | GitHub | **No AWS IAM action** | GitHub REST calls use token read from SSM | HTTPS to configured GitHub API host | No IAM permission can authorize GitHub; token permission is repository-scoped and managed separately. |
| Lambda resource policy (not execution role) | Lambda: `lambda:InvokeFunction`, principal `events.amazonaws.com` | Orchestrator Lambda resource; condition/source ARN is exact `arn:${partition}:events:${region}:${account_id}:rule/${project_name}-demo-alarm-rule` | EventBridge invokes Orchestrator target | Same region/account as rule and Lambda | Keep `aws_lambda_permission` scoped to this rule. Do not grant EventBridge invoke through the Lambda execution role. |
| Both Lambda trust policies | STS: `sts:AssumeRole` | Trust principal `lambda.amazonaws.com` | Lambda assumes execution role | AWS service principal | Trust only Lambda service; do not trust account principals or wildcard services. |

## 3. Selected Bedrock Policy (Primary Only)

This is the intended statement shape after owner confirms the deployment account/partition/region. `${region}` should be the actual deployment region; `us-east-1` is the present recommendation, not a verified account setting.

```json
{
  "Sid": "InvokeNovaLiteDirectInRegion",
  "Effect": "Allow",
  "Action": ["bedrock:InvokeModel"],
  "Resource": [
    "arn:${partition}:bedrock:${region}::foundation-model/amazon.nova-lite-v1:0"
  ]
}
```

If and only if the operator intentionally enables the Nova Pro fallback, add this second exact resource to the same statement or a separately named statement:

```text
arn:${partition}:bedrock:${region}::foundation-model/amazon.nova-pro-v1:0
```

This scoped action supports the current `Converse` operation. Do **not** add `bedrock:InvokeModelWithResponseStream` unless code changes to `ConverseStream` or `InvokeModelWithResponseStream`. Do not add a separate `bedrock:Converse` action; model invocation authorization is the required IAM permission. No profile-management actions (`GetInferenceProfile`, `ListInferenceProfiles`, `CreateInferenceProfile`) are needed at runtime for direct model IDs.

## 4. Cross-Region Inference Alternative — Not Selected

If an owner later chooses the Nova Lite US inference profile `us.amazon.nova-lite-v1:0` from a source region of `us-east-1`, the policy shape must change. Public AWS profile documentation currently lists potential US destinations including `us-east-1`, `us-east-2`, and `us-west-2`; these are not an account-time verification and the table must be rechecked before use.

A profile policy requires:

1. `bedrock:InvokeModel` on the exact system-defined inference-profile ARN, typically `arn:${partition}:bedrock:${source_region}:${account_id}:inference-profile/us.amazon.nova-lite-v1:0` (confirm the ARN returned for the selected profile in the approved environment).
2. `bedrock:InvokeModel` on the exact foundation-model ARN for the model in **every eligible destination Region** for that profile, e.g. for the currently listed US route: `arn:${partition}:bedrock:us-east-1::foundation-model/amazon.nova-lite-v1:0`, `...:us-east-2::foundation-model/amazon.nova-lite-v1:0`, and `...:us-west-2::foundation-model/amazon.nova-lite-v1:0`.
3. Organization SCPs/region restrictions and account model access must permit all possible destination Regions.

Do not use `arn:...:foundation-model/*`, all-region `*`, or broad `bedrock:*` to avoid identifying the profile destinations. If an exact current profile ARN/destination list cannot be established, do not enable this route; keep direct regional invocation.

## 5. Existing Terraform IAM vs Recommended Matrix

R0 implementation now builds the Nova Lite foundation-model ARN directly and conditionally adds the exact Nova Pro ARN only when `enable_nova_pro_fallback` is true. `terraform/iam.tf` grants only `bedrock:InvokeModel` on that local list. There is no inference-profile ARN or cross-Region route in the current implementation. Account/Region rendering and AWS policy evaluation remain unverified.

Other current runtime permissions align to code at the action-intent level:

- Demo role log writes only to Demo log group.
- Orchestrator role log writes only to its own group.
- Orchestrator reads bounded Demo logs with `FilterLogEvents`.
- Orchestrator reads the configured SSM token parameter with `GetParameter`.
- EventBridge invocation is a Lambda resource permission scoped to the one rule, not a role action.

No additional runtime AWS service action was found in the inspected MVP code. Do not grant broad deployer actions to Lambda roles. Deployment-user IAM is a separate policy and remains outside this matrix.

## 6. SSM Token State Caveat

R0 implementation removed the Terraform-managed `aws_ssm_parameter` resource; the Orchestrator still receives the configured parameter path and its role has `ssm:GetParameter` on the exact path-derived ARN. The SecureString must be provisioned/rotated out-of-band. If an existing Terraform state tracks the removed resource, an authorized operator must review and perform a state-only unmanagement before any future apply; no state was inspected or changed here. This transition and historical state exposure remain pending.

## 7. Verification Checklist (No Live Calls Performed)

Before enabling Bedrock in the approved deployment environment:

- [ ] Owner confirms account, partition and actual deployment Region.
- [ ] Confirm Nova Lite direct model availability/access and quota for that exact account/Region from the current official support/model-access surface.
- [ ] Confirm configured ID is exactly `amazon.nova-lite-v1:0`; no inference profile prefix.
- [ ] Render primary ARN with actual partition/Region and compare to the model invocation ARN format in AWS docs.
- [ ] Ensure role contains only `bedrock:InvokeModel` for the exact primary model ARN; no stream or inference-profile permission.
- [ ] Decide whether Nova Pro fallback is actually enabled. If yes, add only its exact regional ARN and test configuration switching offline.
- [ ] Review IAM policy against org SCPs/permission boundaries and use approved policy simulation/review; this document did not run a simulator.
- [ ] Use a separately approved synthetic `Converse` smoke test in the real account. Never log prompt or sensitive output; no live test was executed for R0.

## 8. Official AWS References

1. [Bedrock model inference IAM prerequisites](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-prereq.html)
2. [Converse API](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html)
3. [Inference profiles and cross-Region routing](https://docs.aws.amazon.com/bedrock/latest/userguide/cross-region-inference.html)
4. [Supported Regions/models for inference profiles](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles-support.html)
5. [Amazon Bedrock service authorization reference](https://docs.aws.amazon.com/service-authorization/latest/reference/list_amazonbedrock.html)
6. [Lambda resource-based permission for EventBridge](https://docs.aws.amazon.com/lambda/latest/dg/services-cloudwatchevents.html)
7. [CloudWatch Logs IAM permissions reference](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/permissions-reference-cwl.html)
8. [SSM Parameter Store IAM actions/resources](https://docs.aws.amazon.com/systems-manager/latest/userguide/security_iam_service-with-iam.html)
9. [Amazon Bedrock pricing](https://aws.amazon.com/bedrock/pricing/)
