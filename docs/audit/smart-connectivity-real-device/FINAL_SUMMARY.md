# Bàn giao nghiệm thu Smart Connectivity và Android

Kết quả mới nhất sau lần nạp do chủ thiết bị thực hiện nằm ở [nghiệm thu lại quét Wi‑Fi và FCM](FINAL_FIX_FCM_ACCEPTANCE.md). Phần dưới ghi đợt nghiệm thu A → B → A và lần đầu build ứng viên.

ESP32_001 đã chuyển qua hotspot Windows 2,4 GHz, nhận IPv4, mở lại phiên MQTT và gửi telemetry. Sau khi tắt hotspot, ESP32 tự trở lại mạng A, được chủ thiết bị xác nhận trên điện thoại. Hồ sơ B được giữ theo quyết định của chủ thiết bị. Hotspot Windows đã tắt và trả về băng tần Auto.

ADB xác minh đúng ứng dụng Android production 1.3.0 đã ký. Bluetooth discovery, GATT, xác thực mã OLED, từ chối mã sai online, đọc hồ sơ và đổi Wi‑Fi đều có bằng chứng thiết bị thật. Android offline quét thấy ESP32 nhưng lượt mở GATT gián đoạn. Quét mạng Wi‑Fi qua GATT thất bại trên bo hiện tại. Đã sửa active dwell từ 90 lên 120 ms/kênh trong hai bộ source và build ứng viên production từ sửa đổi `0f231a2`.

| Hạng mục | Kết quả |
| --- | --- |
| Chuyển A → B và hồi phục A | 1/1 mỗi chiều. B Off → MQTT mới quan sát được 20,799 giây. Frame khôi phục đầu tiên sau 21,045 giây. |
| ESP32 và Cloud | Telemetry trở lại qua MQTT/Worker/Supabase. WebSocket ghi OFFLINE rồi ONLINE. |
| Firebase direct test | Một tin TEST chỉ gửi đúng thiết bị đã đối chiếu token. HTTP 200, Android chưa quan sát được delivery. |
| MQ‑2 | 360/360 bản ghi gần nhất đều 4095; DO và điện áp thực chưa có quan sát. |
| Firmware ứng viên | 1.300.032 byte. Sau căn sector còn 8.192 byte trong OTA slot. SHA‑256 `237baede2b8ec60b97b18eab45a7fa768fab79f056bcba79e74abd45ce0345a8`. Bản binary có cấu hình production được mã hóa DPAPI trong kho cục bộ. |

Thông tin về ca còn mở nằm trong [ma trận nghiệm thu](ACCEPTANCE_MATRIX.csv), [số đo](TEST_METRICS.csv) và [hạng mục còn mở](REMAINING_ISSUES.md). Hồ sơ nguồn gốc ban đầu là checkpoint `b21d00c`. Firmware trên bo, Rule V3, giao diện và APK giữ nguyên. Không reset, flash, kích hoạt tải hoặc deploy lại cloud.

Để nghiệm thu ứng viên, trước hết xác minh bảo vệ đầu ra của cả bơm, quạt và còi khi reset. Sau khi có cửa sổ phù hợp, đối chiếu backup mới và layout/slot trên bo, kiểm SHA‑256 image rồi cập nhật riêng app slot đã xác minh. Giữ NVS và metadata theo [kế hoạch rollback](../../smart-connectivity-release/ROLLBACK_PLAN.md). Sau cập nhật, chạy lại BLE scan, SoftAP scan và hồi phục MQTT trước khi đánh dấu sửa lỗi trên bo.
