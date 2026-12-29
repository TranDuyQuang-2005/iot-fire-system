# Checklist chốt dự án

- [x] Git checkpoint, dữ liệu Phase 0–9 và các fixture đã xác minh được kế thừa.
- [x] Android 1.3.0/6 và COM7 được kiểm thụ động.
- [x] Hotspot B, MQTT/TLS và Supabase được kiểm trước/sau lượt thử mạng.
- [x] I07 và Phase 10C đã đóng theo xác nhận của chủ dự án.
- [x] Ứng viên fixture có sửa lập lịch scan, priority, phản hồi SoftAP và build ID, có kiểm hồi quy host.
- [x] Hai báo cáo, ma trận dữ liệu, deck, poster, demo và storyboard đã tập hợp.
- [ ] A trở thành mạng đang phục vụ và B giữ dự phòng.
- [ ] Xác minh binary live và hồi quy scan, BLE offline, SoftAP trên bo thật.
- [ ] Dữ liệu WebSocket từ phiên Web đã xác thực sau lượt đổi mạng.
- [ ] Hoàn thành HW-01–06 theo phạm vi chưa đạt.
- [ ] Cohort độc lập và nhãn xác nhận trước Shadow Mode.

[Ma trận](PRODUCT_ACCEPTANCE_MATRIX.csv) · [Blocker](REMAINING_BLOCKERS.md)

## Phát hành An Tâm 1.3.1

| ID | Hạng mục | Trạng thái | Bước kiểm tra tiếp |
|---|---|---|---|
| R01 | Hợp nhất firmware | FIXED_LOCAL | Nghiệm thu quét trên ESP32 |
| R02 | Smart Connectivity | PASS_STAGING | Kiểm tra A 2,4 GHz và fallback B |
| R03 | Form kết nối Wi-Fi | PASS_STAGING | Chạy trên APK đã cài |
| R04 | Nhập mã OLED | PASS_STAGING | Nghiệm thu phiên mới trên bo |
| R05 | Tương phản và thông báo | PASS_STAGING | Xem lớp thông báo trong Android thực |
| R06 | Responsive | PASS_STAGING | Kiểm bàn phím Android |
| R07 | Biểu đồ | PASS_REAL | Theo dõi khi chuyển mạng |
| R08 | Portal SoftAP | PASS_STAGING | Chạy captive portal đến MQTT thật |
| R09 | Build firmware thật | BUILD_PASS | Kiểm image đang chạy |
| R10 | Nạp COM7 | FLASH_VERIFIED | Xác minh build runtime và kết nối |
| R11 | Web và APK | PASS_REAL | Nghiệm thu các màn hình kết nối trên 1.3.1 |
| R12 | Hosting | PASS_PRODUCTION | Kiểm tra phiên Web xác thực |
| R13-SCAN | Wi-Fi Scan online và offline | PASS_REAL | Lưu kết quả 3/3 online và 3/3 Android offline |
| R13-BLE | Lưu mạng A qua BLE khi Android offline | PASS_REAL | Kiểm điểm ưu tiên A/B và khả năng quay về B |
| R13-SOFTAP | SoftAP từ portal đến MQTT | PASS_REAL | Kiểm tra tự mở SoftAP khi mất cả hai mạng |
| R13-FALLBACK | Tự chuyển Wi-Fi và khôi phục MQTT | PASS_OWNER_CONFIRMED | Theo dõi vận hành dài hạn |
| R13 | Multi-WiFi A → B → A | BLOCKED | Theo dõi kết nối dài hạn |
| R14 | HW-01–06 | BLOCKED | Đo các HW còn thiếu |
| R15 | Nghiên cứu và FCM | INHERITED_PASS | Giữ kết quả I07 PASS_OWNER_CONFIRMED |
| R16 | GitHub | PASS_PRODUCTION | Xác minh origin/main |
| R17 | Bàn giao | BUILD_PASS | Đối chiếu SHA-256 với tệp nhận được |
| R18 | Checkpoint | FIXED_LOCAL | Tiếp tục theo các điều kiện chưa đạt |

Rule V3 giữ nguyên 141 rule, 33 chuyển trạng thái, 7 trạng thái, HOT 32/30 °C, cutoff bơm 30 giây, F11, guard GPIO, watchdog, durable outbox, ACK và watermark theo đối chiếu vùng mã thay đổi. FCM kế thừa PASS_OWNER_CONFIRMED.
