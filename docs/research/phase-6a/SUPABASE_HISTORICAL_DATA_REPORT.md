# Lịch sử Supabase của ESP32_001

Database production được đọc qua PostgREST với credential lưu cục bộ. PostgreSQL Session pooler xác minh TLS bằng CA dự án nhưng credential DPAPI không qua xác thực. Fallback dùng GET/HEAD của Data API. Không thay credential, role hay RLS. Schema OpenAPI của chính project được đọc trước khi chọn cột. Chỉ truy vấn mã ESP32_001, thiết bị duy nhất được xác định thuộc phạm vi nghiên cứu.

Mốc khóa UTC **2026‑12‑28 05:57:03.518988**, tương đương 12:57:03.518988 ICT. Keyset dùng `Id` tăng dần, kết hợp cột timestamp và ID lớn nhất trong phạm vi. Mỗi lần tối đa 500 dòng, nghỉ 0,25 giây giữa trang. Lần hoàn chỉnh dùng 34 yêu cầu chỉ đọc, đối chiếu count exact qua HEAD trước và sau từng export. Lần đầu dừng vì định dạng timestamp PostgreSQL có hai chữ số phần lẻ. Parser được sửa để chuẩn hóa microseconds và tiếp tục với cùng mốc UTC.

| Bảng | Số dòng | Trang | Dòng đầu UTC | Dòng cuối UTC |
|---|---:|---:|---|---|
| SensorReadings | 5.675 | 12 | 2026‑12‑09 15:47:37.259 | 2026‑12‑28 05:57:00.623 |
| Events | 218 | 1 | 2026‑11‑17 07:06:55.203102 | 2026‑12‑28 05:51:04.589390 |
| Alerts | 94 | 1 | 2026‑11‑17 07:06:55.221306 | 2026‑12‑28 05:51:04.589390 |
| Commands | 118 | 1 | 2026‑11‑17 07:09:37.930374 | 2026‑12‑27 15:37:42.228 |

**6.105 dòng** tổng ở bốn bảng là các loại bản ghi khác nhau. Bộ đọc xác minh duy nhất thiết bị qua Devices. OpenAPI thấy TelemetryWatermarks, nhưng GET nhận HTTP 403 và không có dữ liệu bảng này trong gói. `Users`, `UserPushTokens`, `AuditLogs`, trường RequestedBy/AcknowledgedBy và free-text Message không được truy xuất ở cấp bản ghi.

SensorReadings là lịch sử telemetry và state quan sát được. Schema REST không liệt kê bảng telemetry packet riêng, boot session riêng hay state history riêng. Các cột trường boot, sequence và timestamp nguồn của từng frame không xuất hiện trong SensorReadings. Trường event OccurredAt/SentAt và SourceUptimeMs được giữ theo schema. [Độ đầy đủ](HISTORICAL_DATA_COMPLETENESS.md)
