# Amazon Bedrock Model & Routing Research — AWS Self-Healing

**Research date:** 2026-12-10. **Scope:** public AWS documentation and source-code compatibility only. No AWS account/console/API/CLI, Bedrock invocation, or GitHub service was accessed. AWS account availability, quotas, pricing applicability and permissions remain unverified.

## Decision Summary

**Preferred deployment candidate:** Amazon Nova Lite v1, direct in-region invocation in `us-east-1` using `modelId = amazon.nova-lite-v1:0` through the existing Bedrock Runtime `Converse` API.

**Fallback candidate:** Amazon Nova Pro v1, also direct in-region in `us-east-1` using `modelId = amazon.nova-pro-v1:0`. This is a deliberate configuration switch, not automatic runtime fallback; enable its exact model ARN in IAM only when the owner elects to make it available.

**Routing:** Do not use a cross-Region inference profile for the MVP. Direct invocation is listed for the proposed region and avoids implicit destination-region routing, broader IAM, region governance/SCP complications, and changes to the current single-region setup. The recommendation uses the repository’s existing `us-east-1` sample default; the deployment owner must confirm the actual account and region.

**R0 state:** The architectural selection is concrete, but AWS-account availability/access and actual price/quotas have not been tested. Thus R0-2 is **DECIDED (architecture), PENDING VERIFICATION (account)**, not live verified.

## 1. Existing Application Requirements

The current adapter in [`lambda/orchestrator/model_client.py`](../../lambda/orchestrator/model_client.py) calls `bedrock-runtime` `converse()` with system/user text messages, `temperature=0.0`, and configurable `maxTokens` default 1500. It extracts text blocks and then calls the strict validator in [`response_validation.py`](../../lambda/orchestrator/response_validation.py). The validator requires an exact seven-key JSON object, exact nested evidence/change keys, risk `low|medium|high`, and `requires_human_approval=true`. The proposal then passes a separate Terraform-only patch validator.

The prompt/evidence budget is modest (12,000 characters total prompt cap; 50 log lines; 15-minute log window). No image/video inputs or long-context workload is currently used. The model’s job is bounded incident analysis and one small Terraform environment-variable correction, not autonomous execution. A model response never bypasses validation or human PR review.

## 2. Candidate Comparison

| Candidate | Model/API identifier | Converse / JSON contract | Capacity relevant to MVP | Region and routing | Indicative on-demand token pricing | Assessment |
|---|---|---|---|---|---|---|
| **Amazon Nova Lite v1 — preferred** | `amazon.nova-lite-v1:0` | Bedrock model card lists Converse. Model card does not establish native JSON-schema constrained output for this model; keep prompt-only JSON instructions plus the existing strict parser/patch validator. | 300K context; up to 10K output tokens. 1,500 output cap is comfortably below model ceiling. Text input/output supported; multimodal features unused. | Direct invocation documented in `us-east-1`. Proposed source and processing region both `us-east-1`; no inference profile. | Public standard list rate commonly shown as about **$0.06 / 1M input** and **$0.24 / 1M output**. Verify the current region/rate on AWS pricing before deployment. | Lowest-cost fit for short text inputs; existing adapter can use it by changing only the configured ID. No empirical patch-quality claim is made. |
| **Amazon Nova Pro v1 — fallback** | `amazon.nova-pro-v1:0` | Converse supported. Treat JSON as prompt-constrained and validate in code; do not rely on native schema enforcement unless the specific current model card explicitly documents it. | 300K context; up to 10K output tokens. | Direct invocation documented in `us-east-1`; no inference profile required for the recommended path. | Public standard list rate commonly shown as about **$0.80 / 1M input** and **$3.20 / 1M output**. Verify the current region/rate on AWS pricing before deployment. | Same family/interface and local-region model ARN pattern, with stronger general capability headroom at materially higher token price. Use only if offline scenario evaluation or controlled owner review shows Lite quality is insufficient. |
| Anthropic Claude Haiku 4.5 — considered, not selected | `anthropic.claude-haiku-4-5-20251001-v1:0`; US profile form `us.anthropic.claude-haiku-4-5-20251001-v1:0` | Converse supported. AWS structured-output documentation lists native schema-format support for eligible models; confirm this exact model/profile remains in that support set before relying on it. | 200K context; model card lists up to 64K output. Much more than required. | For the proposed on-demand path, use a supported inference profile; US profile can route across US destination Regions. Exact source/destination mapping must be checked for the chosen source Region. | Public standard rate commonly shown around **$1 / 1M input** and **$5 / 1M output**; verify current AWS regional pricing. | Capable and offers native schema-format advantages if documented for the exact model, but profile routing, destination IAM and governance add complexity. Not justified by current small MVP prompt or strict app-side validation. |

> Pricing is an indicative public on-demand comparison, not a quote, account rate, or guarantee. Region, routing profile, service tier, prompt length, output length, caching and future AWS price changes can alter cost. AWS pricing page is the authority at deployment time.

### Simple cost illustration

Using 3,000 input tokens and the current 1,500 output-token cap as a deliberately rough example, public listed rates imply approximately:

- Nova Lite: `(3,000 × $0.06 + 1,500 × $0.24) / 1,000,000 ≈ $0.00054` per invocation.
- Nova Pro: approximately `$0.0072` per invocation.
- Claude Haiku 4.5 at the indicative rates above: approximately `$0.0105` per invocation.

The actual input token count is not exactly `MAX_INPUT_CHARS / 4`; this is a directional comparison only. Logging, Lambda, retries and other AWS charges are excluded.

## 3. Recommended Configuration

| Setting | Recommendation | Evidence status |
|---|---|---|
| `MODEL_MODE` | `bedrock` in deployed Terraform; retain Python local default `mock` | Current source already implements this split. |
| `BEDROCK_MODEL_ID` | Primary `amazon.nova-lite-v1:0`; manual fallback `amazon.nova-pro-v1:0` only after deliberate operator/config selection | Official model IDs documented; account activation and model invocation not verified. |
| `aws_region` / adapter region | `us-east-1` for the proposed MVP deployment, matching current repository default; confirm account owner decision before deployment | Public docs list regional support; no account-region confirmation. |
| Invocation | Existing `bedrock-runtime` `converse()` call; do not change to InvokeModel or ConverseStream | Matches the current Python adapter. |
| Inference mode | Direct regional on-demand model ID; no profile prefix/ARN for preferred or fallback | Preferred for least privilege and predictable region boundary. |
| `temperature` | Keep `0.0` | Current adapter and deterministic extraction task. |
| `maxTokens` | Keep `1500` | Existing Terraform/Python default; ample for strict seven-field response and patch. |
| JSON enforcement | Keep current prompt instructions and exact local `parse_and_validate_response`; keep patch validator authoritative | No native structured-output dependency added. A model response failing validation fails closed. |
| Automatic model fallback | None | Existing adapter has one model ID and no fallback chain; avoid new behavior. Fallback is a manually selected/configured alternative. |

## 4. Cross-Region Evaluation

A US geographic profile such as `us.amazon.nova-lite-v1:0` can route requests across eligible US Regions. That can improve capacity resilience, but processing may occur in a destination Region other than the Lambda's source Region. AWS IAM guidance requires authorizing the inference profile and applicable underlying foundation-model resources in every eligible destination Region; organization SCP/region restrictions must also permit the path.

For a Nova Lite profile called in `us-east-1`, public profile documentation maps routing across the US set including `us-east-1`, `us-east-2`, and `us-west-2`. The precise mapping may change; an account operator must inspect the current `GetInferenceProfile`/console result before an approved switch. This contract does **not** enable that path and does not grant destination-region permissions.

Direct invocation is selected because current MVP needs do not justify those additional routing and IAM variables. If direct capacity or availability is insufficient, revisit as an explicit architecture change and update the R0-3 matrix first.

## 5. Structured Output and Patch Safety

- The selected Nova Lite path will return ordinary text via Converse. This research does not rely on native JSON-schema constrained decoding for Nova Lite v1.
- The system prompt already demands JSON and the response validator rejects malformed, missing, extra, unsafe, or non-human-approved fields. The patch validator independently constrains edits. Keep all three controls.
- Do not treat JSON validity as patch safety. The schema alone cannot authorize Terraform behavior.
- If model-output failure becomes material, first measure it using synthetic/offline fixtures and approved controlled model tests. A later native-schema integration would require confirming the exact model/API support, adding a schema to the Converse request, fake-client tests, and retaining local validation. It is not required to close this architecture decision.

## 6. Compatibility and Required Integration Changes

R0 finalization has now applied the selected model configuration and related source-level fixes. The chosen ID is accepted by the generic `BEDROCK_MODEL_ID` configuration and existing `Converse` adapter. Current implementation status:

1. **Implemented:** Terraform default/example use `amazon.nova-lite-v1:0`; account/Region verification remains required before deployment.
2. **Implemented:** IAM grants the exact Nova Lite direct ARN and adds only the exact Nova Pro ARN when `enable_nova_pro_fallback=true`.
3. **Implemented:** `bedrock:InvokeModel` only; no stream permission or profile ARN for non-streaming Converse.
4. **Preserved:** `max_output_tokens=1500`, `temperature=0.0`, strict response validation and separate patch validation.
5. **Implemented offline:** fake-client test checks the Nova Lite model ID, Converse settings and validated response. Static IAM/environment tests cover the source contract; no live calls were made.
6. **Pending Person 2 R1-4:** remove obsolete “Amazon Ergo” terminology from broader project documentation after verifying current counts and wording.

## 7. Verification Classification

### Verified from public AWS documentation (not from the user’s account)

- Nova Lite and Nova Pro have model IDs, model cards, Converse support and documented regional availability for the proposed direct path.
- Their public model cards list 300K context and 10K maximum output.
- Bedrock Converse accepts model ID and inference configuration; non-streaming invocation maps to `bedrock:InvokeModel` permissions.
- A system-defined cross-Region inference profile routes to a documented set of destination Regions; cross-Region IAM must cover the profile plus underlying model resources in eligible Regions.
- Public price page provides token-based on-demand pricing; numbers above are a dated directional snapshot, not a deployment quote.

### Recommended architecture (not account-verified)

- Nova Lite direct in `us-east-1` as primary; Nova Pro direct as manual fallback; no profile routing; strict local validator remains authoritative.

### Pending AWS account verification

- `us-east-1` is the actual target account region and the selected model IDs are enabled/available to the account.
- Service quotas, organization SCPs, region allowlists, account-specific access, runtime permission, and current price.
- `bedrock:InvokeModel` authorization succeeds against the final exact foundation-model ARN.

**Approved verification procedure for later deployment readiness:** owner confirms account/region; in an authorized environment inspect the current model/region support pages and Bedrock model-access status; make a small approved `Converse` test using synthetic non-sensitive input and the same execution role; verify CloudTrail/CloudWatch evidence without logging prompts or secrets. No such call was performed here.

## 8. Official AWS References

All links are AWS documentation/pricing sources. Recheck them before deployment because catalog, support and prices change.

1. [Amazon Nova Lite model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-nova-lite.html)
2. [Amazon Nova Pro model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-nova-pro.html)
3. [Anthropic Claude Haiku 4.5 model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-haiku-4-5.html)
4. [Supported models and Regions](https://docs.aws.amazon.com/bedrock/latest/userguide/models-supported.html)
5. [Supported Regions and models for inference profiles](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles-support.html)
6. [Cross-Region inference](https://docs.aws.amazon.com/bedrock/latest/userguide/cross-region-inference.html)
7. [Converse API](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html)
8. [Structured outputs](https://docs.aws.amazon.com/bedrock/latest/userguide/structured-output.html)
9. [Prerequisites for model inference / IAM](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-prereq.html)
10. [Amazon Bedrock pricing](https://aws.amazon.com/bedrock/pricing/)
11. [IAM actions for Amazon Bedrock](https://docs.aws.amazon.com/service-authorization/latest/reference/list_amazonbedrock.html)
