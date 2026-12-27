# Phase 1A · Hạng mục còn mở

| Hạng mục | Trạng thái |
|---|---|
| Nhiều ESP32 thật, ADC/DHT/GPIO và jitter | UNVERIFIED. Chạy kế hoạch phần cứng Phase 0C. |
| MQTT, DB triển khai, SignalR và Android nhiều thiết bị | UNVERIFIED. Benchmark hiện là SQLite + dispatch in-process. |
| Home/Room/Device roles và migration dashboard | Nguyên mẫu và thiết kế. |
| Nhãn HOLD/rule trùng, replay trace thực | Chưa bao phủ toàn bộ. Giữ raw input và guard. |
| Dataset REAL_DEVICE | Chưa thu hoặc huấn luyện. Cần provenance và kiểm chất lượng. |

Phase 1B ưu tiên thử phần cứng và nhiều ESP32 trên broker staging, ACL/provisioning, load test lặp với SQL và SignalR, rồi chuẩn hóa dataset thật.
