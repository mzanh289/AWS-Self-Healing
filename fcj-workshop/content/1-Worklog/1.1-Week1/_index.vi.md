---
title: "Nhật ký công việc Tuần 1"
date: 2026-12-14
weight: 1
chapter: false
pre: " <b> 1.1. </b> "
---

# NHẬT KÝ TUẦN 1

**Kỳ báo cáo:** 01/10/2026 – 08/10/2026

*Bản nháp hồi cứu: vui lòng xác nhận hoạt động và ngày dự kiến có đúng với trải nghiệm của bạn trước khi nộp.*

### Mục tiêu Tuần 1:

- Làm quen với dự án AWS Self-Healing Agent và bài toán vận hành đám mây mà dự án hướng tới.
- Tìm hiểu các nhóm dịch vụ AWS chính và vai trò của chúng trong một ứng dụng cloud.
- Bắt đầu sử dụng tài liệu AWS và làm quen với AWS Management Console.

### Công việc cần thực hiện trong tuần:

Ôn tập kiến thức AWS nền tảng và liên hệ các khái niệm dịch vụ với kịch bản xử lý incident Lambda của dự án.

### Nhật ký công việc hằng ngày

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 2 | - Đọc brief dự án và xác định sự cố Lambda mà hệ thống cần chẩn đoán.<br>  + Ghi lại mục tiêu học tập và phân biệt phát hiện incident với thay đổi production.<br>  + Liệt kê các thuật ngữ AWS cần tìm hiểu thêm. | 01/10/2026 | 01/10/2026 | [Proposal dự án](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/2-Proposal/_index.vi.md) |
| Day 3 | - Khảo sát các nhóm dịch vụ AWS: compute, storage, database, networking, security và monitoring.<br>  + Liên hệ từng nhóm với một ứng dụng web hoặc serverless đơn giản.<br>  + Ghi chú dịch vụ nào liên quan trực tiếp đến xử lý incident. | 02/10/2026 | 02/10/2026 | [AWS Products](https://aws.amazon.com/products/) · [Tài liệu AWS](https://docs.aws.amazon.com/) |
| Day 4 | - Tìm hiểu AWS Region, tài khoản và AWS Management Console.<br>  + Làm quen cách tìm tài liệu dịch vụ và cách console hiển thị tài nguyên theo Region.<br>  + Ôn tập khái niệm trách nhiệm chung và an toàn tài khoản. | 05/10/2026 | 05/10/2026 | [AWS Global Infrastructure](https://aws.amazon.com/about-aws/global-infrastructure/) · [AWS Management Console](https://docs.aws.amazon.com/awsconsolehelpdocs/latest/gsg/getting-started.html) |
| Day 5 | - Tìm hiểu nhập môn AWS Identity and Access Management.<br>  + Phân biệt danh tính, permission policy và role dùng cho workload.<br>  + Ghi lại lý do quyền truy cập nên giới hạn theo nhiệm vụ. | 07/10/2026 | 07/10/2026 | [What is IAM?](https://docs.aws.amazon.com/IAM/latest/UserGuide/introduction.html) |
| Day 6 | - Tóm tắt cách các dịch vụ AWS đã học có thể hỗ trợ dự án thực tập.<br>  + Liên hệ Lambda execution với monitoring và xử lý incident.<br>  + Chuẩn bị câu hỏi về log, alarm và event trigger cho tuần sau. | 08/10/2026 | 08/10/2026 | [Tổng quan AWS Lambda](https://docs.aws.amazon.com/lambda/latest/dg/welcome.html) · [Proposal dự án](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/2-Proposal/_index.vi.md) |

### Kết quả Tuần 1:

- Xây dựng vốn thuật ngữ ban đầu về dịch vụ AWS và vai trò của chúng trong triển khai, vận hành ứng dụng.
- Liên hệ kịch bản incident Lambda của dự án với hệ sinh thái dịch vụ AWS rộng hơn thay vì chỉ nhìn vào lỗi riêng lẻ.
- Tạo nền tảng để tìm hiểu IAM, CloudWatch và phản ứng theo sự kiện trong Tuần 2.

[← Tổng quan Worklog](../) · [Tuần 2 →](../1.2-week2/)
