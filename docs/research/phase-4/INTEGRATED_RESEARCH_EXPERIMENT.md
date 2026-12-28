# Thực nghiệm transport–AI và Twin

Dùng cùng 20 lượt Large Scale 3 đã qua audit, 121 gói/lượt và cùng deadline 120 s tính từ đầu thu. So dòng dữ liệu gốc, send-once, durable FIFO và giữ chỗ thích nghi với 24 slot mỗi run. Điều kiện interrupted mô hình hóa mất kết nối từ tick 70 đến trước 101, mất gói/ACK và độ trễ. Điều kiện combined gắn thêm thiếu CO và lỗi rail giả lập. Nhãn lấy từ điều kiện đã công bố, không dùng để ưu tiên gói. Gói đến sau 120 s được lưu trong số eventual, không xuất hiện trong đặc trưng lúc chấm. Tính cụ thể thời gian cảnh báo theo onset vẫn BLOCKED.

| So sánh V5, Large Scale 3 | Gói ở mốc / 2.420 | Gói cuối cùng | F1 | Recall | FP/10 | Coverage |
|---|---:|---:|---:|---:|---:|---:|
| Gốc sạch | 2.420 | 2.420 | 0,615 | 0,80 | 8 | 100% |
| Phối hợp, gửi một lần | 1.620 | 1.640 | 0,522 | 0,60 | 7 | 100% |
| Phối hợp, durable FIFO | 2.000 | 2.220 | 0,750 | 0,90 | 5 | 100% |
| Phối hợp, giữ chỗ thích nghi | 2.000 | 2.100 | 0,609 | 0,70 | 6 | 100% |

Cùng số gói tại deadline có thể cho F1 khác nhau vì nội dung và thứ tự khác nhau. FIFO trong ca này có kết quả V5 tốt nhất. RF trong workload phối hợp có F1 0,500 với FIFO so với 0,560 khi gửi một lần. Đánh giá CPU/latency số đo lưu theo lượt và tick đối với đường truyền mô phỏng.

Chạy thêm nhánh Twin cùng logic firmware trên bộ dữ liệu tương thích và các đầu ra ảo, rồi replay record Twin qua các biến thể queue. EN‑54 không có ADC MQ‑2, DHT và cờ flame tương đương, nên nhánh có nhãn đánh giá riêng transport–AI. Hai kết quả cung cấp bằng chứng riêng về dữ liệu tới deadline và bất biến đường điều khiển.
