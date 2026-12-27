# Xác minh production ngày 2026-12-27 UTC

Cloudflare Worker V3 và Firebase Hosting vẫn phục vụ bản đã triển khai ở checkpoint `062b4a8`. Phiên nghiệm thu không deploy lại cloud và kế thừa Supabase V3 đã backup, restore thử và áp migration. [Biên bản rollout](PRODUCTION_CLOUD_DEPLOYED.md)

| Thành phần | Kết quả kiểm |
| --- | --- |
| Cloudflare Worker | Health 200; CORS Hosting đạt; REST có xác thực đọc danh sách và bản ghi gần nhất của ESP32_001, cả hai 200; REST/realtime thiếu auth trả 401. |
| WebSocket | Đã mở phiên có xác thực 101, subprotocol `iot-fire`, nhận `pong`. Chưa có frame telemetry mới từ ESP32. |
| Webhook | Telemetry, event và command-response đều trả 401 khi thiếu xác thực và 400 với JSON `null` đã xác thực. |
| EMQX | Management API HTTP 200, 0 phiên lúc 06:31:52 UTC. TLS/ACL được kế thừa từ kiểm tra production trước, với CONNECT/SUBACK đạt. |
| Supabase | Bản ghi ESP32_001 gần nhất có thời điểm nhận **2026-12-09 17:11:25.263 UTC**. Đây là dữ liệu lịch sử. |
| Firebase | Login và entry JS trả 200; SHA‑256 JS trùng bản đã phát hành. |
| Chuỗi ESP32 → EMQX → Worker → Supabase → Web/Android | **BLOCKED**. Chưa nhận telemetry mới từ thiết bị thật. Kiểm ingest thiết bị, phân loại fresh/stale, frame realtime có payload và ACK sự kiện thật còn mở. |

KPI live trong phép kiểm này gồm 2/2 REST có xác thực trả 200, 1/1 bắt tay WebSocket và ping/pong đạt, 3/3 webhook kiểm đúng hợp đồng xác thực/payload, 0 phiên MQTT tại thời điểm đọc và không quan sát được telemetry mới. Các ca watchdog, thời gian reconnect và ACK từ bo chưa có số đo.
