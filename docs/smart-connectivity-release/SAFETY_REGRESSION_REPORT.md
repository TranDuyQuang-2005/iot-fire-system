# Hồi quy an toàn

Các tệp pin map, ngưỡng, types và durable store khớp checkpoint caa654aa. Phiên này không sửa main.cpp của firmware, vòng điều khiển local, logic GPIO, ngưỡng 32/30 °C, cutoff 30 giây, F02, F05, F11 hoặc F16. BLE và SoftAP chỉ thay đổi profile mạng trong task mạng riêng. Firmware dùng cờ quyền do vòng local cập nhật để ngừng provisioning trong trạng thái bất thường.

Host test kiểm quyền mở phiên, Wi-Fi online, cooldown, timeout, một chủ phiên và ngân sách xác thực. Build không thay thế đo GPIO, relay, NVS khi mất điện, watchdog dưới tải hoặc coexistence. Chưa xác nhận bàn thử đã cách ly tải, nên COM7 chỉ đọc thụ động. HW-01–06 còn mở.
