# Hồi quy an toàn

So sánh source với caa654aa. Config, ngưỡng, durable store, actuator, state machine và RESET rule không sửa. Thay đổi firmware giới hạn ở kết nối, khung OLED cấu hình, truyền cờ cho phép từ vòng local và dung lượng stack của network task. Arduino và PlatformIO đồng bộ source.

Kế thừa Rule Baseline V3, state transitions và test evidence theo phiên bản đã pin. Vòng local tiếp tục đọc Flame, DHT, MQ2 và điều khiển actuator độc lập. Các phép đo GPIO/relay, cutoff 30 giây, pump fence qua reboot, jitter, NVS power loss, FCM và watchdog dưới tải vẫn BLOCKED cho nghiệm thu. Không gửi lệnh actuator hoặc cảnh báo thử production.
