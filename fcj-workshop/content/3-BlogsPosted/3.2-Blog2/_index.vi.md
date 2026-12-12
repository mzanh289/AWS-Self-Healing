---
title: "Blog 2"
date: 2026-12-12
weight: 2
chapter: false
pre: " <b> 3.2. </b> "
---

# Chẩn đoán EC2 vẫn chạy nhưng ứng dụng sập — Phân biệt lỗi 502 và 504

- **Cộng đồng đăng tải:** [AWS Study Group](https://www.facebook.com/groups/awsstudygroupfcj)
- **Tác giả (Tài khoản Facebook):** Phạm Phúc Tiến
- **Liên kết bài đăng Facebook:** [Xem bài viết gốc trên AWS Study Group](https://www.facebook.com/share/p/18rYoP9uXj/)

---

### Tổng quan
Một tình huống rất phổ biến khi vận hành trên AWS là máy ảo EC2 vẫn hiển thị trạng thái `Running`, nhưng người dùng lại gặp lỗi **HTTP 502** hoặc **HTTP 504**. Trạng thái `Running` chỉ xác nhận máy ảo đang bật, không chứng minh web server, ứng dụng phía sau hay đường truyền từ Application Load Balancer (ALB) đang hoạt động bình thường. Thay vì khởi động lại EC2 ngay lập tức, đội vận hành nên khoanh vùng có hệ thống theo hướng từ ngoài vào trong:

`User → DNS/Internet → ALB → Target Group → Security Group/NACL → OS/Port → Web Server → Application → Database/Dependency`

![Sơ đồ chẩn đoán EC2 vẫn chạy nhưng ứng dụng sập — Phân biệt lỗi 502 và 504](/images/3-blogs/blog2-ec2-502-504.png)

---

### Phân biệt HTTP 502 và HTTP 504
- **HTTP 502 Bad Gateway:** Cho thấy ALB nhận được phản hồi không hợp lệ hoặc không thể thiết lập kết nối đúng với target (web server không chạy hoặc sai port, ứng dụng ngắt kết nối đột ngột, lệch giao thức HTTP/HTTPS hoặc bị Security Group/NACL chặn).
- **HTTP 504 Gateway Timeout:** Cho thấy ALB không nhận được phản hồi trong thời gian chờ quy định (ứng dụng xử lý quá lâu, cạn worker, chờ database/API bên thứ ba quá lâu, NACL chặn chiều gói tin phản hồi hoặc cấu hình idle timeout chưa đồng bộ).

---

### Checklist kiểm tra từ ngoài vào trong

1. **Xác định lớp phát sinh lỗi:** So sánh hai metric CloudWatch `HTTPCode_ELB_5XX_Count` (do ALB tạo) và `HTTPCode_Target_5XX_Count` (do target trả về), kết hợp tra cứu ALB Access Log.
2. **Kiểm tra Target Group và Health Check:** Xác nhận trạng thái target, cổng kết nối, giao thức HTTP/HTTPS, đường dẫn health check gọn nhẹ, mã phản hồi `200` và thời gian chờ.
3. **Kiểm tra Security Group, Network ACL và Route Table:** Đảm bảo Security Group của EC2 chỉ mở cổng ứng dụng cho Security Group của ALB (tránh mở `0.0.0.0/0`), đồng thời rà soát cả chiều đi và chiều về (ephemeral ports) trên NACL vì NACL hoạt động theo cơ chế stateless.
4. **Kiểm tra bên trong EC2 qua AWS Systems Manager:** Sử dụng Session Manager hoặc Run Command (không cần mở cổng SSH công khai) để kiểm tra port đang LISTEN, tiến trình web server, phản hồi tại `localhost` và tài nguyên hệ điều hành.
5. **Kiểm tra Web Server (Nginx / Apache):** Rà soát cấu hình `proxy_pass`, trạng thái upstream, độ bão hòa worker process, `proxy_read_timeout` và sự đồng nhất giao thức HTTP/HTTPS.
6. **Kiểm tra Application và Dependency:** Rà soát log ứng dụng và tracing để phát hiện timeout kết nối cơ sở dữ liệu, cạn thread pool, deadlock, truy vấn chậm, rò rỉ bộ nhớ hoặc sai biến môi trường.
7. **Kiểm tra giới hạn tài nguyên hệ thống:** CPU thấp không đồng nghĩa hệ thống khỏe — cần theo dõi thêm RAM/OOM Kill, dung lượng đĩa/inode, file descriptor và connection pool (đẩy về CloudWatch bằng CloudWatch Agent).

---

### Nguyên tắc vận hành cần lưu ý
- Không thay đổi đồng thời nhiều thành phần; ghi nhận mốc thời gian và target bị ảnh hưởng để bảo toàn bằng chứng khoanh vùng.
- Tránh khởi động lại EC2 theo cảm tính vì dễ làm mất dấu vết trong log mà không giải quyết được nguyên nhân gốc.
- Đồng bộ thông số timeout xuyên suốt từ ALB, Nginx/Apache đến application server và database client.

---

### Tài liệu tham khảo
- [AWS — Troubleshoot Your Application Load Balancers](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-troubleshooting.html)
- [AWS — Response Code Metrics for Elastic Load Balancing](https://docs.aws.amazon.com/elasticloadbalancing/latest/classic/ts-elb-http-errors.html)
- [AWS — AWSSupport-TroubleshootALB5XXErrors Runbook](https://docs.aws.amazon.com/systems-manager-automation-runbooks/latest/userguide/automation-awssupport-troubleshootalb5xxerrors.html)
- [AWS — Application Load Balancer CloudWatch Metrics](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-cloudwatch-metrics.html)
- [AWS — Security Group Rules](https://docs.aws.amazon.com/vpc/latest/userguide/security-group-rules.html)
- [AWS — Control Subnet Traffic with Network ACLs](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-network-acls.html)
- [AWS — AWS Systems Manager Run Command](https://docs.aws.amazon.com/systems-manager/latest/userguide/run-command.html)
- [AWS — Install the CloudWatch Agent Using Systems Manager](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/installing-cloudwatch-agent-ssm.html)
