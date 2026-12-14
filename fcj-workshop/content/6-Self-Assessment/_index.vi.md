---
title: "Tự đánh giá"
aliases:
  - /vi/6-self-evaluation/
date: 2026-12-13
weight: 6
chapter: false
pre: " <b> 6. </b> "
---

> **Bản nháp cần người viết xác nhận.** Các mức dưới đây là đề xuất tự đánh giá dựa trên artifact và báo cáo dự án; không phải đánh giá của mentor hoặc người hướng dẫn. Chỉ repository không thể xác định những công việc nào do cá nhân tôi trực tiếp thực hiện. Hãy xác nhận mức đánh giá và cá nhân hóa phần phản ánh trước khi nộp.

## Giới thiệu về bản tự đánh giá

Thời gian thực tập của tôi là **01/10/2026 – 01/01/2027**, với dự án AWS Self-Healing là chủ đề kỹ thuật chính trong báo cáo này. Dự án kết hợp các dịch vụ AWS hướng sự kiện, orchestration serverless, thu thập evidence có giới hạn, validation, kiểm thử và GitHub pull request cần con người review. Tôi dùng bản tự đánh giá này để nhìn lại tiến độ trong kỳ thực tập, xác định điều mà tài liệu dự án thể hiện và nhận diện những nội dung cần tiếp tục thực hành. Các mức đánh giá hiện là bản nháp để tôi đối chiếu với trải nghiệm thực tế của mình.

## Tiêu chí tự đánh giá

| STT | Tiêu chí | Mô tả | Tốt | Khá | Trung bình |
|---:|---|---|:---:|:---:|:---:|
| 1 | Chuyên cần và Quản lý thời gian | Mức độ tham gia hoạt động theo lịch, hoàn thành đúng thời hạn đã thống nhất và duy trì ghi chép công việc đáng tin cậy. Repository không có bảng điểm danh hoặc timesheet cá nhân được ghi đồng thời. |  | X |  |
| 2 | Thái độ học tập và Tính chủ động | Sẵn sàng học khái niệm cloud mới, tìm hiểu câu hỏi của dự án và theo sát tiến trình từ yêu cầu đến kiểm thử, bàn giao. Người viết cần tự xác nhận mức độ chủ động của mình. |  | X |  |
| 3 | Hiểu biết về AWS | Hiểu vai trò của Lambda, CloudWatch, EventBridge, IAM, SSM, DynamoDB, S3 state và Bedrock trong workflow được tài liệu hóa. Artifact dự án không tự xác nhận mức độ thành thạo cá nhân. |  | X |  |
| 4 | Phát triển và Triển khai phần mềm | Khả năng hiểu và triển khai các thành phần workflow bằng Python cùng hạ tầng Terraform, bao gồm tương tác giữa các thành phần. Việc source tồn tại không chứng minh cá nhân là tác giả. |  | X |  |
| 5 | Kiểm thử và Xác minh | Khả năng thiết kế, chạy, diễn giải và báo cáo test đúng phạm vi. Báo cáo có ngày ghi nhận các checkpoint test offline; đây không phải kiểm tra AWS live hay bằng chứng cá nhân đã chạy test. | X |  |  |
| 6 | Nhận thức về Bảo mật và An toàn | Hiểu về thu thập evidence có giới hạn, allowlist, hạn chế của redaction, patch validation, least privilege và human review bắt buộc. Tài liệu vẫn ghi nhận một số rủi ro còn lại. | X |  |  |
| 7 | Giải quyết vấn đề và Tư duy độ tin cậy | Khả năng phân tích event không hợp lệ, gửi trùng, retry, kết quả pull request chưa rõ, failure queue và khôi phục thủ công. Một số giả định về dịch vụ cloud cần được xác minh live thêm. |  | X |  |
| 8 | Tài liệu hóa và Giao tiếp kỹ thuật | Khả năng giải thích rõ kiến trúc, phạm vi test, giới hạn vận hành và các bước dự án trong tài liệu kỹ thuật và báo cáo song ngữ. Cần xác nhận phần tài liệu cá nhân đã viết. | X |  |  |
| 9 | Sử dụng Công cụ phát triển và Quản lý phiên bản | Sử dụng hiệu quả source control, test, Terraform và quy trình phát triển. Lịch sử repository không ghi đầy đủ cách làm việc của từng cá nhân. |  | X |  |
| 10 | Hợp tác và Giao tiếp | Tham gia trao đổi, phối hợp và giao tiếp rõ ràng với bạn học hoặc mentor. Artifact hiện có không cung cấp bằng chứng đáng tin cậy để đánh giá mức độ hợp tác cá nhân. |  |  | X |
| 11 | Trách nhiệm nghề nghiệp và Xử lý evidence | Cẩn trọng khi phân biệt đã triển khai, test offline, live được handover báo cáo và kết quả chưa xác minh; tránh khẳng định thiếu căn cứ về merge, triển khai bản sửa hoặc recovery. | X |  |  |
| 12 | Tiến độ tổng thể và Sẵn sàng cải thiện | Tiến độ đạt mục tiêu dự án và khả năng xử lý khoảng trống còn lại. Tài liệu hiện có vẫn ghi nhận các mục cần xác minh; kỳ báo cáo cuối chưa có evidence tính đến 13/12/2026. |  | X |  |

## Tự phản ánh

Quá trình tìm hiểu dự án AWS Self-Healing giúp tôi kết nối kiến trúc cloud với các bước vận hành khi xảy ra incident. Thiết kế được tài liệu hóa dùng Lambda cùng CloudWatch và EventBridge để chuyển một lỗi có kiểm soát tới Orchestrator, thu thập evidence có giới hạn, validation kết quả phân tích và chuẩn bị GitHub pull request để con người review. Điều này cho thấy kiến trúc serverless không chỉ là tập hợp dịch vụ: contract của event, quyền truy cập, retry, state và xử lý lỗi cũng ảnh hưởng đến độ tin cậy của workflow.

Tài liệu dự án cũng phân biệt kiểm thử offline với xác minh trên cloud. Các báo cáo có ngày ghi nhận những checkpoint test offline; một báo cáo handover sau đó mô tả workflow đã triển khai và một lần chạy Bedrock-to-GitHub-PR live. Handover là evidence của dự án, không phải kiểm tra độc lập môi trường AWS hiện tại. PR được báo cáo là chưa merge; việc triển khai bản sửa đề xuất và khôi phục dịch vụ sau thay đổi chưa được xác minh ở đây. Sự phân biệt này giúp tôi hiểu khoảng cách giữa prototype hoạt động về kỹ thuật và một hệ thống sẵn sàng production.

Dự án cũng cho thấy vì sao cần kiểm soát an toàn khi hệ thống có AI có thể đề xuất thay đổi mã. Evidence cần được giới hạn, redaction dữ liệu nhạy cảm vẫn có rủi ro còn lại, patch phải được validation và human review cần là một gate rõ ràng. Trước khi nộp phần phản ánh này, tôi cần bổ sung ví dụ cụ thể về những phần mình trực tiếp tìm hiểu, thiết kế, triển khai, kiểm thử, review hoặc viết tài liệu, đồng thời xóa mọi nội dung không khớp trải nghiệm thật.

## Cần cải thiện

- **Kinh nghiệm vận hành AWS thực tế:** Tăng kinh nghiệm triển khai được cấp quyền, rà soát IAM, giám sát CloudWatch, cleanup và health check sau thay đổi; lưu evidence có ngày cho từng tuyên bố vận hành.
- **Kiểm thử hệ thống phân tán:** Mở rộng kiểm thử concurrency, retry, hết hạn lease, gửi trùng và kết quả API bên ngoài chưa rõ; sau đó đối chiếu hành vi test local với semantics thực tế của dịch vụ.
- **Observability và trao đổi incident:** Cải thiện liên kết giữa correlation ID, structured log, alarm, kết quả pull request và hướng dẫn khôi phục thủ công rõ ràng.
- **Xác minh bảo mật và xử lý evidence:** Xem redaction là một lớp bảo vệ; kiểm thử tình huống dữ liệu nhạy cảm thực tế và rà soát retention, quyền truy cập cùng ranh giới dịch vụ model.
- **Ghi chép công việc đồng thời:** Duy trì ghi chép hằng ngày hoặc hằng tuần khi công việc diễn ra để ngày thực hiện, đóng góp cá nhân, evidence và trạng thái dự án không phải dựng lại về sau.

## Thang đánh giá

- **Tốt:** Có thể hỗ trợ mức đánh giá bằng ví dụ nhất quán từ chính công việc của mình và giải thích giới hạn của evidence.
- **Khá:** Kinh nghiệm đang phát triển hoặc evidence mới chứng minh một phần; cần thực hành thêm để thể hiện tiêu chí một cách nhất quán.
- **Trung bình:** Cần thực hành đáng kể hoặc bổ sung evidence đáng tin cậy trước khi kết luận tiêu chí đã được thể hiện.

Đây là các mức tự đánh giá dự thảo để sinh viên xác nhận, không phải mức do mentor hoặc người hướng dẫn chấm.
