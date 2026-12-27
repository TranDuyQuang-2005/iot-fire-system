# SoftAP và Captive Portal

Ca tự mở SoftAP sau khi mọi AP lưu không khả dụng được đánh dấu **BLOCKED**. ESP32 đã quay lại A và app cho thấy ba hồ sơ. Chưa xác minh cách làm mất toàn bộ AP chỉ với mạng thử do phiên này quản lý. Router A và các mạng khác không bị tắt. NVS giữ nguyên và ESP32 không bị reset.

Android chưa kết nối `AnTam-ESP32_001-Setup`, chưa xác minh Captive Portal tự bật, xác thực OLED qua HTTP, timeout/cooldown hoặc tự đóng sau kết nối trên thiết bị thật. Sửa firmware quét Wi‑Fi áp dụng cho hàm được cả BLE và Portal gọi; chưa xác nhận qua RF trên bo. Cần một cửa sổ đã xác nhận với các AP có thể phục hồi và dữ liệu truy cập mạng gốc sẵn ở giao diện cục bộ.
