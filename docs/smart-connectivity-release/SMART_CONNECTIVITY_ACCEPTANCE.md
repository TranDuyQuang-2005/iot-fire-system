# Ma trận nghiệm thu Smart Connectivity

| Hạng mục | Kết quả | Bằng chứng hoặc điều kiện |
| --- | --- | --- |
| Build PlatformIO, Arduino core 2.0.17 và image production | PASS build kế thừa | SHA và kích thước image kiểm lại trước flash. |
| Boot ứng dụng, OLED, cảm biến, watchdog | BLOCKED | Firmware mới chưa chạy trên bo. |
| Wi‑Fi đã lưu, Multi-WiFi và chuyển mạng ưu tiên | PASS host kế thừa; BLOCKED bo | Kiểm lần lượt mạng đã lưu trên môi trường thử đã duyệt. |
| Tự mở provisioning khi hết mạng, SoftAP và mã OLED | PASS host/build kế thừa; BLOCKED bo | Cần quan sát bản production trên bo. |
| BLE discovery, mã xác thực và đổi Wi‑Fi trên Android | PASS build kế thừa; BLOCKED thiết bị | Android nghiệm thu thủ công. |
| MQTT reconnect, dữ liệu cloud mới, realtime và ACK sự kiện thật | BLOCKED | Broker và endpoint cloud đã kiểm. ESP32 chưa có phiên MQTT. |
| HW‑01 Flame, HW‑02 Pump, HW‑03 Relay/boot | BLOCKED | Cần bàn thử đã bảo vệ và phép đo phù hợp. |
| HW‑04 Mạng, HW‑05 Mất nguồn/outbox, HW‑06 NVS | BLOCKED | Cần fixture và hồ sơ vật lý trong điều kiện đã duyệt. |
| Android 1.3.0 và FCM | PASS checksum APK; UNVERIFIED điện thoại | Chủ thiết bị tự cài, xem checklist bên dưới. |

Kết quả chi tiết SC‑01–25 ở [ma trận checkpoint](WIFI_BLE_ACCEPTANCE_REPORT.md). KPI còn thiếu gồm số lần boot, reconnect và watchdog trên firmware mới, thời gian chọn mạng, số phiên BLE/SoftAP trên bo, độ trễ GPIO/relay, telemetry thực địa và thời gian ACK sự kiện thật. Giá trị chưa đo không được ghi là 0 hoặc PASS.

## Tự kiểm tra Android sau khi firmware phù hợp đã được nạp

1. Cài APK production 1.3.0, mở An Tâm và vào **Thiết bị → Cài đặt kết nối**. Bật Bluetooth và cấp quyền Thiết bị ở gần. Quét gần ESP32, chọn đúng thiết bị, chọn **Mở phiên đổi Wi‑Fi** và đối chiếu mã OLED.
2. Dùng một mạng 2,4 GHz được phép và lưu thêm một hồ sơ mạng thứ hai. Trong khung nghiệm thu an toàn, xác nhận thiết bị chọn mạng dự phòng khi mạng ưu tiên không khả dụng và giữ mạng cũ nếu mật khẩu mới nhập sai.
3. Khi thiết bị tự mở provisioning theo kịch bản đã duyệt, kết nối `AnTam-ESP32_001-Setup` bằng thông tin OLED và mở `http://192.168.4.1/`. Xác nhận portal tự đóng sau khi kết nối thành công.
4. Trên Dashboard, đối chiếu đúng Device ID và thời điểm bản ghi mới. Xác nhận trạng thái offline/stale khi không có dữ liệu mới. Kiểm FCM foreground, background và khi ứng dụng đã đóng bằng sự kiện đã duyệt trong môi trường staging.

Xem [hướng dẫn chi tiết](USER_WIFI_SETUP_GUIDE.md) và [checklist Android](ANDROID_MANUAL_ACCEPTANCE_CHECKLIST.md).
