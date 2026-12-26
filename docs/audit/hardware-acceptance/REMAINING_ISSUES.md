# Checkpoint và các việc mở

- ESP32 gửi telemetry thật đến PostgreSQL staging. Bản sửa watchdog đã nạp và ổn định trong cửa sổ theo dõi.
- HW-01–06, các nhánh F11/F16 trên bo và đối chiếu Twin qua chuyển trạng thái còn thiếu phép đo vật lý. Đã chuẩn hóa 12 mẫu `AN_TAM_REAL` từ UART và 15 mẫu từ MQTT trong hai phạm vi phê duyệt.
- Firebase staging thiếu, ma trận FCM chưa bắt đầu. WebView đã nhận dữ liệu SIM. Dashboard cũng đã xác minh dữ liệu ESP32 thật.
- F05 giữ cấu hình FIFO. Chờ phép đo HW-06 trước quyết định quota/capacity.
- SB112 đã profile bản chính thức; chưa có mốc onset độc lập. Mendeley V1 mới xác minh metadata. Checklist Phase 2B chưa đạt điều kiện huấn luyện/eval cháy.
