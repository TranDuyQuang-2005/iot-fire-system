# Kiểm kê ESP32, cảm biến và môi trường

Chủ dự án có một bộ ESP32 hoàn chỉnh. Windows chưa nhận diện cổng COM trong kiểm tra thụ động. Model in trên bo, USB driver/COM, phiên bản firmware đang flash, relay/cảm biến định danh lô và máy Android vẫn cần xác nhận. `esp32dev` là target build; không coi là xác nhận model vật lý.

| Thành phần | Cấu hình repo |
|---|---|
| MQ-2 | AO GPIO 34, DO GPIO 35 |
| DHT22 | GPIO 18 |
| Flame | GPIO 23 |
| Quạt, bơm | GPIO 25, 21 với output relay theo polarity trong config |
| Còi, LED đỏ/xanh | GPIO 19, 13, 14 |
| OLED | SDA 32, SCL 33 |
| Arduino CLI và PlatformIO | Artifact Phase 0C từ CLI 1.5.1 / ESP32 core 3.3.12 và PlatformIO espressif32 6.12.0 / core 2.0.17. SHA trong `../phase-0c/evidence/FIRMWARE_ARTIFACTS.json`. |

Stage software dùng Windows, Aedes, .NET ASP.NET, PostgreSQL tạm trên loopback, SignalR và Chromium. Android SDK/ADB tồn tại nhưng không khởi động ADB hay kết nối máy. Ghi số serial nội bộ đã bút danh, dây/fixture thực tế, ảnh board label, driver, COM và người cho phép khi cắm máy.
