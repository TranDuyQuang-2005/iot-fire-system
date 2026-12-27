# Thiết kế database nhiều thiết bị

| Bảng đề xuất | Khóa và quan hệ | Hành vi |
|---|---|---|
| Home, HomeMembership, Room | Unique (home,user); room FK home | Resolve tenant trước thao tác. |
| Device, DeviceGrant, DeviceHealth | DeviceCode unique; room FK; source và access riêng | Health ghi last seen, chất lượng, firmware và outbox. |
| TelemetryReading, TelemetryWatermark | Unique theo device/boot/seq, ingestion ID cho legacy | CAS trước projection, truy vấn theo device/thời gian. |
| DeviceEvent, Alert | Unique (device,sourceEventId); alert liên kết event | Dedupe trong transaction; bảo toàn historical. |
| Command, CommandTransition | ID bất biến, scoped device, terminal có điều kiện | Audit actor và kết quả/reason. |

Phase 0C có migration watermark/attestation/event timing. Phase 1A dùng SQLite cục bộ với device, member, room, telemetry, event, watermark và command. Tách file DB và identity giữa simulation và production. Có thể migrate thiết bị hiện có vào Home/Room mặc định và kiểm đường dẫn client cũ trước rollout.
