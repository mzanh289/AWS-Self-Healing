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
Một trong những tình huống dễ gây nhầm lẫn khi vận hành AWS là EC2 vẫn ở trạng thái `Running` nhưng người dùng lại nhận lỗi **502** hoặc **504**. Điều này không mâu thuẫn: EC2 chỉ cho biết máy ảo còn hoạt động, không chứng minh web server, ứng dụng phía sau hay đường kết nối từ Application Load Balancer đến EC2 đang khỏe.

Khi gặp sự cố, thay vì khởi động lại EC2 ngay lập tức, hãy kiểm tra theo hướng từ ngoài vào trong:
`User → DNS/Internet → ALB → Target Group → Security Group/NACL → OS/Port → Web Server → Application → Database/Dependency`

Mỗi lớp đều là một điểm có thể làm đứt đường đi của request.

![Sơ đồ chẩn đoán EC2 vẫn chạy nhưng ứng dụng sập — Phân biệt lỗi 502 và 504](/images/3-blogs/blog2-ec2-502-504.png)

---

### 502 và 504 khác nhau như thế nào?
- **HTTP 502 Bad Gateway** thường cho thấy ALB nhận được phản hồi không hợp lệ hoặc không thể thiết lập kết nối đúng với target. Các nguyên nhân thường gặp gồm:
  - Web server không chạy hoặc không lắng nghe đúng port.
  - Ứng dụng đóng kết nối đột ngột.
  - ALB kết nối tới target nhưng nhận response sai hoặc lỗi ở tầng giao thức.
  - Cấu hình HTTP/HTTPS giữa listener, target group và web server không khớp.
  - Security Group hoặc Network ACL chặn đường kết nối.
- **HTTP 504 Gateway Timeout** thường cho thấy ALB không nhận được phản hồi trong thời gian chờ. Nguyên nhân có thể là:
  - Ứng dụng xử lý quá lâu.
  - Web server bị treo hoặc cạn worker.
  - Kết nối từ ứng dụng đến database/API bên ngoài bị timeout.
  - Route table, NACL hoặc Security Group làm mất kết nối.
  - ALB idle timeout hoặc timeout của ứng dụng không phù hợp.

Nói ngắn gọn: **502** thường nghiêng về lỗi kết nối hoặc phản hồi không hợp lệ; **504** nghiêng về việc chờ phản hồi quá lâu. Tuy nhiên, luôn cần kiểm tra log và metric thay vì kết luận chỉ dựa trên mã lỗi.

---

### Cheat Sheet: Kiểm tra từ ngoài vào trong

#### 1. Xác định lỗi đến từ đâu
- Kiểm tra người dùng nhận lỗi từ ALB, CloudFront, API Gateway hay từ chính ứng dụng; xem response header, thời điểm xảy ra lỗi và request ID nếu có.
- Trong CloudWatch, so sánh `HTTPCode_ELB_5XX_Count` và `HTTPCode_Target_5XX_Count`. Nếu lỗi do ALB tạo ra, tập trung vào kết nối đến target; nếu lỗi do target trả về, đi sâu vào web server và ứng dụng.
- Bật hoặc kiểm tra ALB access log để xem request nào timeout, target nào được chọn và thời gian xử lý ở từng giai đoạn.

#### 2. Kiểm tra Target Group và Health Check
- Vào Target Group và kiểm tra trạng thái target. Nếu target `Unhealthy`, đọc kỹ nguyên nhân health check thất bại:
  - Sai port hoặc sai protocol HTTP/HTTPS.
  - Sai health check path.
  - Ứng dụng trả mã khác `200`.
  - Response vượt quá thời gian cho phép.
  - Target không nhận được kết nối từ ALB.
- Health check path nên là endpoint nhẹ, không phụ thuộc vào thao tác quá nặng hoặc database nếu không cần thiết. Một EC2 `Running` nhưng target `Unhealthy` vẫn khiến ALB không phục vụ được request.

#### 3. Kiểm tra Security Group và Network ACL
- Security Group của EC2 phải cho phép inbound từ Security Group của ALB vào đúng port ứng dụng (80, 443, 8080 hoặc 3000). Không nên mở port ứng dụng cho toàn bộ Internet nếu chỉ ALB cần truy cập.
- Đồng thời kiểm tra Security Group của ALB, outbound rule, Network ACL của subnet và route table. NACL là **stateless** nên cần xem cả chiều đi và chiều về, bao gồm các ephemeral port. Đây là điểm rất hay gây lỗi 504 khi gói tin phản hồi không quay lại được.

#### 4. Kiểm tra từ bên trong EC2
- Nếu có **AWS Systems Manager**, dùng Run Command hoặc Session Manager để kiểm tra mà không cần mở SSH ra Internet. Lần lượt xác nhận:
  - Port có đang `LISTEN` không.
  - Process web server có tồn tại không.
  - Endpoint local có trả response không.
  - CPU, memory và disk có bị cạn không.
  - File descriptor hoặc connection pool có đạt giới hạn không.
- Kiểm tra theo chuỗi logic:
  - `ALB → private IP:port của EC2`
  - `EC2 → localhost:port của web server`
  - `Web server → localhost hoặc upstream của application`
- Nếu `localhost` không phản hồi, lỗi nằm ở OS, web server hoặc application, không còn là vấn đề của ALB.

#### 5. Kiểm tra Web Server
- Với Nginx hoặc Apache, kiểm tra access log và error log tại thời điểm lỗi. Các nguyên nhân phổ biến gồm:
  - Nginx `proxy_pass` sai địa chỉ hoặc sai port.
  - Upstream application bị down.
  - Worker process bị đầy.
  - `proxy_read_timeout` quá thấp.
  - Nginx dùng HTTPS tới upstream nhưng upstream chỉ hỗ trợ HTTP.
  - Web server nhận request nhưng đóng kết nối do lỗi cấu hình.
- Nếu Nginx trả 502, cần phân biệt 502 do Nginx tạo ra với 502 do ALB tạo ra bằng response header và log ở cả hai lớp.

#### 6. Kiểm tra Application và Dependency
- Nếu web server còn hoạt động nhưng request vẫn timeout, kiểm tra application log và tracing:
  - Database connection timeout hoặc query chậm.
  - API bên thứ ba không phản hồi.
  - Deadlock hoặc thread pool bị cạn.
  - Garbage collection quá lâu hoặc memory leak.
  - Cấu hình environment variable sai.
  - Ứng dụng khởi động chưa hoàn tất nhưng health check đã đi qua.

#### 7. Kiểm tra tài nguyên và giới hạn hệ thống
- CPU thấp không đồng nghĩa ứng dụng khỏe. Cần kiểm tra thêm memory, swap, disk, inode, load average, số process, số file mở và số kết nối TCP:
  - CPU không cao nhưng worker bị block bởi I/O.
  - Memory gần hết khiến process bị OOM Kill.
  - Disk đầy làm web server không ghi được log hoặc file tạm.
  - Connection pool cạn khiến request mới phải chờ.
  - File descriptor đạt giới hạn khiến ứng dụng không mở thêm socket.
- **CloudWatch Agent** giúp đẩy memory, disk và log hệ điều hành lên CloudWatch để quan sát toàn diện thay vì chỉ nhìn các metric mặc định của EC2.

---

### Sơ đồ điểm đứt gãy

```text
User
  ↓ [DNS hoặc Internet lỗi]
ALB Listener
  ↓ [Listener rule, certificate hoặc timeout lỗi]
Target Group
  ↓ [Target Unhealthy, sai port hoặc health check lỗi]
Security Group / NACL / Route Table
  ↓ [Chặn chiều đi hoặc chiều về]
EC2 OS
  ↓ [CPU, memory, disk, process hoặc port lỗi]
Web Server
  ↓ [Nginx/Apache upstream lỗi]
Application
  ↓ [Database, API ngoài, thread pool hoặc query chậm]
Response về User
```

---

### Tư duy loại trừ khi xử lý sự cố
- Không thay đổi nhiều thành phần cùng lúc vì sẽ mất dấu nguyên nhân; ghi lại thời điểm lỗi, target bị ảnh hưởng và kết quả từng bước.
- **Health check fail:** ưu tiên kiểm tra port, path, protocol, Security Group và log web server.
- **Health check pass nhưng người dùng nhận 502:** kiểm tra request thực tế, response của upstream, ALB access log và web server error log.
- **Người dùng nhận 504:** đo thời gian ở từng lớp, kiểm tra timeout, worker, database và API phụ thuộc.
- **Chỉ một target lỗi:** tập trung vào EC2 hoặc process của target đó.
- **Mọi target cùng lỗi:** kiểm tra ALB, deployment, network policy, shared dependency hoặc cấu hình ứng dụng dùng chung.

---

### Một số lưu ý khi triển khai
- **Health check không phải là synthetic monitoring:** Chỉ kiểm tra điều kiện tối thiểu; nên bổ sung kiểm thử endpoint thực tế và theo dõi tỷ lệ lỗi từ góc nhìn người dùng.
- **Không mở toàn bộ port để thử nhanh:** Kiểm tra đúng Security Group reference và port cần thiết thay vì mở `0.0.0.0/0`.
- **Không restart EC2 ngay lập tức:** Restart có thể làm mất bằng chứng trong log mà không giải quyết lỗi cấu hình hay dependency.
- **Đồng bộ timeout:** ALB, Nginx, application server, database client và API client nên có timeout hợp lý, tránh lớp ngoài timeout trước lớp trong.
- **Chuẩn bị quyền chẩn đoán:** Systems Manager, CloudWatch Agent và quyền đọc log giúp điều tra nhanh mà không cần mở thêm cổng quản trị.

---

### Kết luận
EC2 ở trạng thái `Running` chỉ chứng minh máy ảo chưa tắt. Để xác định ứng dụng có thực sự phục vụ được người dùng hay không, cần kiểm tra toàn bộ đường đi của request từ User, ALB, Target Group, Security Group, OS, Web Server đến Application và các dependency phía sau. Cách xử lý hiệu quả nhất là loại trừ từ ngoài vào trong, kết hợp health check, CloudWatch metric, ALB access log, web server log và kiểm tra trực tiếp trên EC2 để rút ngắn thời gian khoanh vùng sự cố.

---

### Nguồn tham khảo
- [AWS — Troubleshoot Your Application Load Balancers](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-troubleshooting.html)
- [AWS — Response Code Metrics for Elastic Load Balancing](https://docs.aws.amazon.com/elasticloadbalancing/latest/classic/ts-elb-http-errors.html)
- [AWS — AWSSupport-TroubleshootALB5XXErrors](https://docs.aws.amazon.com/systems-manager-automation-runbooks/latest/userguide/automation-awssupport-troubleshootalb5xxerrors.html)
- [AWS — Application Load Balancer CloudWatch Metrics](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-cloudwatch-metrics.html)
- [AWS — Security Group Rules](https://docs.aws.amazon.com/vpc/latest/userguide/security-group-rules.html)
- [AWS — Control Subnet Traffic with Network ACLs](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-network-acls.html)
- [AWS — AWS Systems Manager Run Command](https://docs.aws.amazon.com/systems-manager/latest/userguide/run-command.html)
- [AWS — Install the CloudWatch Agent Using Systems Manager](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/installing-cloudwatch-agent-ssm.html)
