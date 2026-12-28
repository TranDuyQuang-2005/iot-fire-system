# Durable outbox và quyết định AI

| Fixture | Commit trước deadline Send-once / FIFO | Frame đến đúng hạn và đủ mới | Hybrid coverage tại deadline | Fire / nuisance báo tại deadline |
|---|---:|---:|---:|---:|
| Sạch | 351 / 351 | 35 / 35 | 7/7 / 7/7 | 4/4 fire, 1/3 nuisance mỗi nhánh |
| Ngắt 25 giây | 309 / 351 | 14 / 35 | 7/7 / 7/7 | 4/4 fire, 1/3 nuisance mỗi nhánh |
| Ngắt 60 giây | 295 / 316 | 0 / 0 | 0/7 / 0/7 | 4 fire và 3 nuisance UNKNOWN ở mỗi nhánh |

FIFO commit đủ 477 frame và nhận ACK đủ trong cả hai lỗi. Send-once commit 428 và 407 frame khi ngắt 25 và 60 giây, ACK chỉ 342/326. FIFO ngăn 90 duplicate commit ở mỗi lỗi, không tạo duplicate trong ledger. Watermark trong simulator được dùng để ghi nhận gói ngoài thứ tự và truy lịch sử, còn quyết định live tiếp tục cắt theo deadline và age.

Ngắt ngắn làm receipt và độ mới phục hồi, nhưng trong workload này cả hai nhánh đã đủ để ra quyết định nên tăng số gói không cải thiện điểm. Ngắt dài làm thêm 21 commit trước deadline, tất cả vẫn quá cũ ở endpoint. Trace rộng hơn gồm cả thời gian trước outage. Có nuisance ALERT trong cả ba nuisance khi theo dõi toàn cửa sổ của track transport, dù tại endpoint sạch chỉ có một. Mốc tín hiệu trong trace không thể giải thích như tác động do recover. Sai biệt endpoint và nguy cơ báo nhầm trong luồng liên tục cần cả hai thước đo.

Firmware hiện dùng queue telemetry một phần tử ghi đè. F05 durable outbox của event tiếp tục là cơ chế đã ghi nhận từ các phase trước. Số liệu mô phỏng ở đây không xác nhận telemetry durable trên production. [Metrics](TRANSPORT_AI_EXPERIMENT.csv)
