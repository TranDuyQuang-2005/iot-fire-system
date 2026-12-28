# Kiến trúc thống nhất của sản phẩm và nghiên cứu

```mermaid
flowchart LR
  S["DHT / MQ-2 / Flame"] --> E["ESP32 • Rule V3"]
  E --> L["GPIO safety • bơm / quạt / còi"]
  E --> Q["Telemetry / durable event outbox"]
  Q --> M["MQTT TLS • EMQX"]
  M --> C["Cloudflare Worker • watermark"]
  C --> P["Supabase"]
  C --> W["Firebase Hosting / Android • REST + WS"]
  P --> W
  C --> F["FCM tới đăng ký Android"]
  Q -. "snapshot có provenance" .-> T["Transport simulation • commit / ACK"]
  T --> R["Sensor quality / freshness"]
  R --> A["Hybrid advisory ngoại tuyến"]
  S -. "fixture tương thích" .-> V["C++ host Digital Twin"]
  A -. "sidecar quan sát" .-> V
```

Rule V3 vận hành tại ESP32. Worker và client quan sát các giá trị đã nhận. Branch research chỉ đi qua snapshot/fixture, dùng ACK và watermark đặt điều kiện tới hạn trước lớp quality và advisory. Native bộ hiện tại hỗ trợ T/RH/AO/Flame; nguồn bên ngoài dùng native sensor độc lập hoặc projection có căn cứ. Không có cạnh advisory tới firmware, relay, RESET hoặc output safety. [Bất biến Phase 8](../phase-8/SAFETY_INVARIANT_REPORT.md)
