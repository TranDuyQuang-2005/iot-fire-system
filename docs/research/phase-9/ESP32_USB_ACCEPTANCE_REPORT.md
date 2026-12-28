# ESP32 qua USB

Windows nhận Silicon Labs CP210x USB to UART Bridge, COM7, trạng thái OK. Nhật ký lịch sử nhận ESP32 D0WD‑V3 và flash 4 MiB trong ca có phạm vi được phép. Phase 9 chỉ xác minh nhận diện cổng, không mở Serial, reset, đọc ROM, flash hoặc kích hoạt GPIO. DTR/RTS có thể tác động EN/GPIO0 lúc mở cổng. Chưa có sơ đồ/đo giữ an toàn cho cả hai relay và còi trong cửa sổ đó.

Firmware runtime quan sát gián tiếp qua boot epoch 65, processed sequence tăng, uptime tăng, thiết bị ONLINE, HOT/MANUAL. Mẫu mới có DHT OK, AO ở 4095, Flame false và ba cờ tải OFF. Không có startup banner, firmware hash hoặc reset cause từ bo; không xác minh binary quét Wi‑Fi 120 ms/kênh. Uptime trong cửa sổ không đổi epoch, chưa đo watchdog trực tiếp. MQTT và Wi‑Fi cho thao tác đọc production đủ đáp ứng, khi cần SSID/pin/radio trực tiếp cần nguồn quan sát hợp lệ. [Hồ sơ an toàn reset](../../smart-connectivity-release/HARDWARE_SAFETY_VERIFICATION.md)
