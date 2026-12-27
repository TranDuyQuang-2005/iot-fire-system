# Phase 0B · Kiểm thử hồi quy

| Trạng thái | Số ca |
| --- | --- |
| BLOCKED | 2 |
| INHERITED_PASS | 6 |
| NEW_PASS | 35 |
| POLICY_APPROVAL_REQUIRED | 2 |
| REGRESSION_PASS | 113 |
| UNVERIFIED | 4 |

Đếm số dòng TEST_REGISTRY.csv. Tái hiện trước sửa ghi trong log riêng. Build và phân tích tĩnh không được đếm là test PASS.

- Host chạy chính firmware với clock, ADC, DHT22, Flame, GPIO và MQTT giả. 108 assertion bao phủ 32 điều kiện state V2. Điều kiện baseline thứ 33, NORMAL→FIRE do timer cũ, được kiểm chống hồi quy bằng F06. Năm pha xung đo **1.000–1.014 ms** trên harness. MQTT connect chặn 8.000 ms ở baseline. Sau sửa local tiếp tục khi mô phỏng chặn DNS/TCP/TLS/MQTT ngoài vòng điều khiển.
- 10 ca ASP.NET, Aedes, PostgreSQL test và SignalR thật qua loopback. Có packet từ C++ replay, idempotency và ACK sau lưu/restart, RPC Worker transaction, dữ liệu DHT NULL, out-of-order và TIMEOUT. I02 trả firmware response qua MQTT giả, kết hợp với host handler thật cho khóa state. Firebase thực bị tắt.
- Worker 22 Vitest liên quan, Angular 3 test tracker và 5 ca Chromium gồm viewport 390 px, API/SignalR mock. Kết quả QA 1.0.2 kế thừa 6 mục, không chạy lại ma trận pet, animation, theme và bố cục. Native WebView và FCM hệ điều hành còn BLOCKED.

Trace JSON và input NDJSON nằm trong `traces/`. Host chạy từ `tools/firmware-replay/run.ps1`. Tích hợp loopback dùng `tools/phase-0b-integration.mjs` với `ANTAM_TEST_DEPS` trỏ môi trường cục bộ có Aedes, embedded-postgres, MQTT.js. `ANTAM_TEST_OUTPUT` chỉ định thư mục DB tạm.
