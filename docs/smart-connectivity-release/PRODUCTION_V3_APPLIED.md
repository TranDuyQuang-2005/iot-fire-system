# An Tâm · Supabase V3 production

Ngày 2026-12-27 UTC, tiếp tục từ `1337a2b` trên nhánh `feature/an-tam-smart-connectivity`.

## Backup và khôi phục

- Token Management đọc được metadata dự án Iots nhưng API cấp role và API SQL đều trả 403. Token đã xuất hiện trong nhật ký trình duyệt, được thu hồi theo xác nhận của chủ dự án và kiểm lại bằng HTTP 401.
- PostgreSQL production được backup bằng một role tạm thời chỉ đọc, giới hạn quyền đọc schema ứng dụng `public`. Kết nối qua Session pooler sử dụng TLS verify-full. Role được gỡ sau khi backup, và đăng nhập lại bằng role này bị từ chối. Hai credential tạm đã được dọn khỏi máy.
- Backup logical được lưu bằng DPAPI trong kho riêng, tên `an-tam-public-20261227T055742Z.dump.dpapi`. Kích thước gói logical 51.875 byte, SHA‑256 nội dung `04ca6cbbedbff1047017e966bd89c4a3608cbadc8718066d682a8f6926937d8b`, SHA‑256 tệp mã hóa `17b472560d84a2b9aa48c6d9b5c3af7e2fb604fe162759286a27ae3d4c24677d`.
- Đã khôi phục bản backup đó vào PostgreSQL cô lập trên loopback, xác minh 9 bảng ứng dụng trước migration và diễn tập transaction V3 thành công. SHA‑256 SQL `4bce59f3f264a720ae21b68171170b8925cb3586a0254953cdcebfa86947bb4f`.

## Hai migration đã áp trên Iots

- `20261225193058_PostgresPhase0bReliability`
- `20261225202506_PostgresDurableReliability`

Hai migration chạy cùng một transaction đúng với bản SQL đã diễn tập. Catalog production xác nhận cả hai dòng lịch sử, index dedup duy nhất và hợp lệ, bảng `TelemetryWatermarks` có RLS, hai RPC `ingest_iot_fire_event` có quyền thực thi cho `service_role` và không cấp cho client. Backend ASP.NET dùng bảng watermark qua PostgreSQL. Cloudflare Worker ứng viên `b8473ef` lưu trạng thái đó trong Durable Object.

## Điều kiện rollout cloud

- Data API trả HTTP 200 khi kiểm các trường V3 trong `SensorReadings`, `Events` và `Commands`. Ba webhook production xác thực credential và trả HTTP 400 khi nhận body `null`, không ghi dữ liệu thử.
- EMQX ghi nhận 0 phiên ở 06:09:42 UTC. Mốc telemetry gần nhất của ESP32_001 vẫn là 2026-12-09 17:11:25.263 UTC. Chưa xác minh webhook V3 của bản tin thật, ACK sự kiện thật hoặc realtime có xác thực với telemetry mới.
- Chưa chuyển traffic Worker hoặc publish Firebase Hosting. Giữ checkpoint Worker `63a19e40-f7c9-4ac5-a77f-7cd418c111f2`. Đã xác minh tài khoản Firebase có quyền đọc kênh live và phiên bản hiện tại `1e676ba4e9b99da0`.
- Web đã build riêng với tên asset có hash, SHA‑256 index `cf8b6223de34942b136261e6e457b3389badb7247a5b9b8ba0b0303cdae7110e`. APK đã ký 1.3.0 và ESP32 giữ nguyên theo yêu cầu. Phiên này không truy cập COM7, reset hoặc nạp thiết bị.
