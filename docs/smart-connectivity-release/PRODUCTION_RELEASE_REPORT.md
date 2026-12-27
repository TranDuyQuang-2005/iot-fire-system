# An Tâm · Smart Connectivity

| Thành phần | Bằng chứng | Gate production |
| --- | --- | --- |
| Supabase Iots | Chủ dự án xác nhận đã đổi mật khẩu. Bộ PostgreSQL 17.12 đã chuẩn bị trên ổ E và xác minh checksum nhà phát hành. Đã kiểm thử hai migration và logical restore trên PostgreSQL 17.12 với fixture cô lập. Credential DPAPI của mật khẩu mới chưa xuất hiện tại máy, nên chưa xác minh kết nối sau xoay vòng, chưa lấy backup production và chưa chạy migration live. | BLOCKED. Cần credential mới ở kho DPAPI và diễn tập restore từ dữ liệu production. |
| EMQX e1110a86 | API quản trị chỉ đọc trả 200 và 0 phiên tại thời điểm kiểm tra. ESP32_001 trả 404. Kế thừa TLS, rule/connector và phát hiện blacklist từ Production Release Final. | Chưa có CONNECT của principal thiết bị, ACL theo topic hoặc ACK live đã nghiệm thu. |
| Cloudflare iot-fire-worker | Checkpoint active 63a19e40-f7c9-4ac5-a77f-7cd418c111f2. Ứng viên b8473ef. Kế thừa 29 ca Worker local. | Chặn bởi schema/restore và MQTT ACL, tích hợp thực địa. |
| Web Firebase Hosting | Build Angular có trang Cài đặt kết nối. Checkpoint Hosting đã ghi 1798226338448000. | Giữ phiên bản live do chuỗi F11 và E2E chưa đạt. |
| ESP32 | COM7, chip và layout kế thừa. Build fixture SoftAP và BLE bàn thử đã đo tài nguyên. | Chưa nạp. Cần xác minh tải cách ly, MQTT/TLS có credentials và gate phần cứng. |
| Android | Đã build và ký APK 1.2.0 (5) cho môi trường production. Package com.iotfire.monitoring, chứng thư trùng checkpoint chính thức, tài sản Angular khớp build cuối, kiểm không thấy endpoint staging. SHA-256 e0d3da569200795a44340b9312cd51efc7b24ac708b319a0312af40d1e4c4d5e. | Bàn giao để cài thủ công. Nghiệm thu điện thoại còn mở. |

Nhánh feature/an-tam-smart-connectivity bắt đầu từ b8473ef và nhập nguyên snapshot giao diện Android/Web 7a67638, bao gồm ứng viên F11 3e73442. Các fixture frontend staging cũ nằm trên nhánh acceptance đã có. Main feb978c và các nhánh phase giữ nguyên. Không đồng bộ nhánh mới lên main.

Hai migration cần đối chiếu trên production là `20261225193058_PostgresPhase0bReliability` và `20261225202506_PostgresDurableReliability`. Cả hai đã chạy trên PostgreSQL 17.12 với schema fixture. Restore bản dump fixture đạt và trả lại hai ID migration cùng bảng watermark.

Hồ sơ được kế thừa từ Production Release Final và Production Preflight, cùng các checkpoint gốc. Không tìm thấy PROJECT_HANDOVER_An-Tam.zip hoặc bộ tracker gốc trong repository và workspace đã kiểm tra. Bộ tracker của phiên này được tạo trong gói bàn giao.

Kiểm tra trên fixture và kiểm ký APK đã đối chiếu lại với commit cuối. Chứng cứ nằm trong manifest và log kèm ZIP.
