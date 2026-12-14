---
title: "Nhật ký công việc Tuần 6"
date: 2026-12-14
weight: 6
chapter: false
pre: " <b> 1.6. </b> "
---

# NHẬT KÝ TUẦN 6

**Kỳ báo cáo:** 10/11/2026 – 17/11/2026

*Bản nháp hồi cứu: vui lòng xác nhận hoạt động và ngày dự kiến có đúng với trải nghiệm của bạn trước khi nộp.*

### Mục tiêu Tuần 6:

- Tích hợp Bedrock analysis với response validation và patch validation nghiêm ngặt.
- Thiết kế quy trình tạo branch, commit và Pull Request trên GitHub để con người review.
- Bổ sung security guardrails và offline tests trước khi cân nhắc gọi dịch vụ live.

### Công việc cần thực hiện trong tuần:

Phát triển luồng model-to-PR trong khi giới hạn secret, patch đề xuất và side effect trên repository bằng các quy tắc rõ ràng.

### Nhật ký công việc hằng ngày

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 2 | - Triển khai hoặc rà soát ranh giới Bedrock client và mock mode.<br>  + Giữ model selection và inference mode ở dạng cấu hình.<br>  + Dùng mock response để test cục bộ mà không gọi AWS. | 10/11/2026 | 10/11/2026 | [Model client](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/model_client.py) · [Hướng dẫn testing Workshop](https://github.com/mzanh289/AWS-Self-Healing/blob/main/workshop/testing.md) |
| Day 3 | - Validate response fields và file change do model đề xuất.<br>  + Áp dụng allowed-file set và từ chối path/diff không an toàn.<br>  + Tách remediation proposal khỏi thao tác execution hoặc deployment. | 12/11/2026 | 12/11/2026 | [Response validation](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/response_validation.py) · [Patch validation](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/patch_validation.py) |
| Day 4 | - Xây dựng luồng GitHub change trên remediation branch riêng.<br>  + Chuẩn bị commit tối thiểu và Pull Request có mô tả rõ.<br>  + Yêu cầu human review; không bật auto-merge hoặc auto-deploy. | 14/11/2026 | 14/11/2026 | [GitHub client](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/github_client.py) · [GitHub Pull Requests API](https://docs.github.com/en/rest/pulls/pulls) |
| Day 5 | - Áp dụng kiểm soát bảo mật lên incident data và thay đổi được tạo.<br>  + Redact giá trị có dạng credential trước khi đưa vào prompt và log.<br>  + Rà soát IAM scope, secret retrieval và ranh giới prompt injection. | 16/11/2026 | 16/11/2026 | [Redaction module](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/redaction.py) · [Thiết kế bảo mật](https://github.com/mzanh289/AWS-Self-Healing/blob/main/docs/security.md) |
| Day 6 | - Bổ sung offline tests cho event validation, model response, patch safety và pipeline behavior.<br>  + Dùng fixture tổng hợp và mock clients.<br>  + Phân biệt local test với tích hợp AWS/GitHub live. | 17/11/2026 | 17/11/2026 | [Python test suite](https://github.com/mzanh289/AWS-Self-Healing/tree/main/tests) · [Hướng dẫn offline testing](https://github.com/mzanh289/AWS-Self-Healing/blob/main/workshop/testing.md) |

### Kết quả Tuần 6:

- Thiết kế luồng giới hạn từ model output đến GitHub change proposal, với schema checks và allowlist trước repository operations.
- Giữ human approval làm cổng cuối; workflow không tự merge hoặc deploy patch đề xuất.
- Xây dựng kịch bản offline test dùng mock model response và event tổng hợp, chuẩn bị cho tích hợp hạ tầng ở Tuần 7.

[← Tuần 5](../1.5-week5/) · [Tuần 7 →](../1.7-week7/)
