# An Tâm · Cloud production

Triển khai ngày 2026-12-27 UTC từ checkpoint `cacadb7`. Backup, khôi phục thử và hai migration Supabase được kế thừa từ [biên bản V3](PRODUCTION_V3_APPLIED.md).

## Thành phần đang phục vụ

| Thành phần | Phiên bản live | Mốc rollback |
| --- | --- | --- |
| Cloudflare Worker | `a0809374-9349-47fc-bb33-a13c537dcbd7` ở 100%, deployment `a251e6ce-5692-403f-939a-d7553eae9d78` | `63a19e40-f7c9-4ac5-a77f-7cd418c111f2` còn trong deployment ở 0% |
| Firebase Hosting | `314f26d5e87299d9`, live release `1798352840987000` | `1e676ba4e9b99da0`, release `1798226338448000` |

Worker dùng đúng source `b8473ef`. TypeScript và 29 test trong 6 tệp đều đạt. Miniflare xác minh REST, WebSocket, phân loại telemetry cũ và ACK khi phát lại sự kiện bằng dữ liệu cô lập. Phiên bản mới được kiểm ở 0% với version override, sau đó chuyển 100% và chạy lại smoke qua URL live. Khi cần rollback, định tuyến 100% về version trước đã ghi trong bảng. [Cloudflare version overrides](https://developers.cloudflare.com/workers/versions-and-deployments/version-overrides/)

Bản Web có asset đặt tên theo content hash. Kênh preview hết hạn sau một ngày. Đã chuyển đúng version preview sang live trong cùng Firebase site. Hai miền live trả HTTP 200 cho `/`, `/login`, `/devices`. SHA‑256 của main JS, chunk chứa endpoint Worker và stylesheet đều khớp bản kiểm ở preview. Khi cần rollback, phục vụ lại version live trước trong Release history. [Firebase Hosting rollback](https://firebase.google.com/docs/hosting/manage-hosting-resources#roll-back-to-a-previous-version-of-your-site)

## Xác minh production

- Worker health và REST đã xác thực trả 200. CORS cho miền Hosting chính đạt. Đọc được ESP32_001 cùng bản ghi gần nhất trong Supabase. REST và realtime từ chối truy cập thiếu xác thực bằng 401.
- WebSocket đã xác thực mở 101 với subprotocol `iot-fire` và trả `pong`. Chưa có frame telemetry mới từ ESP32.
- Ba webhook telemetry, event và command-response trả 401 nếu thiếu xác thực và 400 khi xác thực đúng nhưng gửi JSON `null`. Phép thử không tạo telemetry, sự kiện, ACK hoặc lệnh điều khiển.
- EMQX `e1110a86` kiểm TLS hostname/CA, MQTT CONNECT 0. SUBACK 0 trên topic command và event-ack của ESP32_001, SUBACK 128 trên hai topic đối chứng. Management API trả 200 và quan sát 0 phiên lúc 06:26:29 UTC. Bản ghi gần nhất của ESP32_001 là 2026-12-09 17:11:25.263 UTC. Telemetry live, ACK sự kiện thật và kết nối lại từ ESP32 vẫn chưa kiểm chứng.
- Rollout dùng Worker và Firebase site đang có, không đổi gói hoặc thêm dịch vụ trả phí.

## ESP32 và Android

Firmware đặt đầu ra về OFF trong `setup()`, sau khi chip đã qua reset và vào ứng dụng. Chưa có sơ đồ hoặc phép đo chứng minh đầu vào bộ điều khiển bơm, quạt và còi giữ trạng thái an toàn suốt reset và ROM boot. COM7 chỉ được xác nhận qua danh sách thiết bị hệ điều hành. Không mở cổng để reset hoặc nạp, giữ nguyên bộ thiết bị. [Espressif GPIO sau reset](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32/schematic-checklist.html)

SoftAP, Multi-WiFi, BLE, Rule Baseline V3 và APK Android đã ký 1.3.0 (versionCode 6) giữ nguyên. SHA‑256 APK `407b370e49870b5c9862f18bbfbc3e63dbeaf35fff791dbca1a8fbd72b5c91a9`.
