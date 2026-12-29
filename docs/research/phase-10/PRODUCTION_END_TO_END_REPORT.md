# Nghiệm thu ESP32 → Web và Android

| Kiểm tra ban đầu | Quan sát |
|---|---|
| EMQX | Phiên ESP32_001 online, laptop xác minh endpoint TLS. |
| Cloudflare/Firebase | Health và Hosting 200. REST/realtime thiếu phiên trả 401. |
| Supabase | Truy vấn 200, ReceivedAt tiến trong cửa sổ. Tuổi mẫu khoảng 2,6 giây ở lần đọc đầu theo HTTP Date. |
| Android | Android 15, An Tâm 1.3.0/6 qua USB, giao diện ban đầu có trạng thái Đã kết nối. |
| Runtime | Mẫu hiện thời NORMAL/AUTO và ba cờ tải OFF. |
| WebSocket/sequence | Inherited PASS có frame và sequence từ Phase 9. Cần phiên Web xác thực để xác minh frame sau lượt chuyển mạng hiện tại. |

Theo dõi sự cố qua broker, timestamp và thay đổi cờ trên Android. Tuổi mẫu tính theo đồng hồ phía dịch vụ. Báo cáo lượt đổi mạng và tình trạng hotspot ở [khôi phục mạng](LONG_TERM_WIFI_RECOVERY_REPORT.md). [Payload và kiểm auth Phase 9](../phase-9/PRODUCTION_END_TO_END_REPORT.md)

## Sau lượt thử mạng A

Worker/Hosting 200, MQTT session 1, Supabase 200, tuổi mẫu cuối 5.946 giây theo HTTP Date. Dữ liệu và trạng thái B còn ổn định trong các lần lấy mẫu. [Bằng chứng đã lọc](evidence/PHASE10_SANITIZED_ACCEPTANCE.json)


Sau khi đóng phiên BLE, Android về dashboard và hiện badge «Đã kết nối». Ảnh cắt của lần kiểm Phase 10 nằm trong assets/Android-online-badge.png của gói bàn giao.

## Phát hành An Tâm 1.3.1

Firebase phiên bản rollback 314f26d5e87299d9. Rollback Hosting theo Firebase Console, chọn phiên bản trong firebase-before.json. Hosting mới PASS_PRODUCTION, tài nguyên main-Q4UV3CQ7.js có SHA-256 4bf17790c799e5a07e69f5e2e09ba91c61c49b8d8146f60e94486e1a077a69eb.

Supabase sau COM7 EMQX 1 phiên, telemetry mới true, mốc 2026-12-29T19:07:30.176+00:00, uptime 36252 ms. Build runtime af01c21. WebSocket phiên Web có đăng nhập Bắt tay HTTP 101. Đọc frame TelemetryUpdated thật sau phục hồi B, sequence 454–461 tăng và timestamp từ 18:58:28Z đến 18:58:42Z. Biểu đồ nhận mẫu đến 18:58:48Z..
