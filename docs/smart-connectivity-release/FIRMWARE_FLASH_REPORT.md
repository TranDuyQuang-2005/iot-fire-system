# Kiểm tra firmware production và trạng thái nạp

| Hạng mục | Kết quả |
| --- | --- |
| Candidate | File DPAPI trong kho cục bộ, giải mã trong bộ nhớ và đối chiếu manifest. |
| SHA‑256 image | `8cc39923ab630a723a31402c72609608c36f8e79a087e70fce73dd618ffc26d1` |
| Kích thước | 1.300.032 / 1.310.720 byte; còn 10.688 byte theo image, 8.192 byte sau căn sector 4 KiB. |
| MQTT | Trong image có hostname production e1110a86 và dấu chứng thư; không có hostname fixture. Cấu hình production dùng TLS 8883 và source cấu hình CA. MQTT từ chính image trên bo chưa kiểm. |
| Backup rollback | Ảnh checkpoint DPAPI 4.194.304 byte; SHA‑256 `cd6c2581d0dc68ebfb41db1920d09643dfb4608974aff0fea71e8c3f0f34651e`. |
| Layout từ backup | NVS 0x9000, otadata 0xe000, app0 0x10000, app1 0x150000, filesystem 0x290000, coredump 0x3f0000. Hai app slot đều 1.310.720 byte. |
| ESP32 và Serial | COM7 CP210x nhận qua hệ điều hành. Không mở Serial mới. Mẫu kế thừa 14 giây trên firmware staging ghi 17 dòng đã lọc, gồm 7 trạng thái NORMAL/AUTO, Wi‑Fi và MQTT offline, không có thông báo watchdog trong cửa sổ đó. |
| Trạng thái nạp | **BLOCKED**. Chưa xác định an toàn tải trong reset, chưa đọc layout trực tiếp và chưa ghi firmware. |

Ứng viên và firmware/Arduino source giữ theo checkpoint. Các mục SoftAP, Multi-WiFi, BLE, provisioning không nút, ngưỡng 32/30 °C, cutoff 30 giây, F02/F05/F11/F16, watchdog, outbox và Device ID được kế thừa ở phạm vi mã và build. Nghiệm thu trên phần cứng nằm trong [ma trận nghiệm thu](SMART_CONNECTIVITY_ACCEPTANCE.md).

Khi điều kiện bảo vệ đầu ra được xác minh, mới đọc flash live, kiểm slot đang được chọn và tạo backup mới của bo. Giới hạn ghi ở app slot đã xác nhận. Yêu cầu kiểm SHA‑256 sau đọc lại, giữ vùng phân vùng, NVS, OTA metadata và filesystem. Xem [kế hoạch rollback](ROLLBACK_PLAN.md).
