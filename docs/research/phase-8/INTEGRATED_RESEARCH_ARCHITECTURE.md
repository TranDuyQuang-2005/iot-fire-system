# Hai track thực nghiệm tích hợp

Track Transport–AI dùng CSV gốc Mendeley → lưới causal → gói fleet giả lập → simulator Phase 5 → commit idempotent, ACK và watermark → gate deadline/freshness → advisory → metric theo trial. Mỗi tick 10 giây đóng một fleet frame. Hai phương án send-once và finite durable FIFO dùng cùng input, capacity 24, cùng kịch bản mất kết nối, mất ACK và lỗi gửi đầu. Giới hạn mô phỏng sử dụng model tick theo giây. Không giả định firmware production đang có durable FIFO cho telemetry.

Track Firmware Twin chiếu quality, pause DHT và Wi‑Fi vào C++ host với clock/outputs ảo. Kết quả Native advisory ghi sidecar tách khỏi control trace. Sơ đồ chung không ánh xạ PM thành MQ‑2 hoặc UV thành Flame. Các kiểm tra cutoff và RESET kế thừa trace cũ và xác minh giữ nguyên dữ liệu qua adapter mới.

Cả hai track dùng thống kê độ mới và cửa sổ đủ dữ liệu, nhưng phạm vi là mô hình lab và host simulation. Kết quả không thay thế parity trên phần cứng hoặc nghiệm thu F05.
