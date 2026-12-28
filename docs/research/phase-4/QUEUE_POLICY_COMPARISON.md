# Đối chứng chính sách hàng đợi

126 thử nghiệm ghép, gồm 7 chính sách, 3 dung lượng (16/40/64 record mỗi thiết bị), 3 thời gian gián đoạn (12/36/66 tick) và 1 hoặc 8 thiết bị. Mỗi thiết bị phát đúng 95 record theo lịch cố định, 30 record nghiêm trọng. Các chính sách dùng một budget 128 byte giả định mỗi slot. Đường nhận mô phỏng commit idempotent và ACK theo ID. Retry không xóa record thất bại khi chưa ACK. Khi quá giới hạn admission, record mới có thể mất và được đếm theo loại.

| Chính sách, 1 thiết bị, 40 slot, 66 tick | Mất toàn bộ | Mất nghiêm trọng | Mất thường | ACK | P95 tick |
|---|---:|---:|---:|---:|---:|
| Gửi một lần | 69 | 22 | 47 | 24 | 3,00 |
| Durable FIFO | 27 | 9 | 18 | 68 | 66,00 |
| Priority fair | 27 | 9 | 18 | 68 | 71,65 |
| Giữ chỗ tĩnh | 33 | 5 | 28 | 62 | 73,95 |
| Giữ chỗ thích nghi | 33 | 3 | 30 | 62 | 74,95 |
| Giữ chỗ và backpressure | 36 | 3 | 33 | 59 | 75,00 |
| Telemetry thưa dưới pressure | 35 | 3 | 32 | 60 | 75,00 |

Giữ chỗ tĩnh dành 25% cho lớp nghiêm trọng. Bản thích nghi tăng lên 50% khi hàng đợi đạt 70%. Lịch ưu tiên giới hạn tối đa ba lượt liên tiếp thuộc lớp nghiêm trọng nếu có record thường đang sẵn, giữ FIFO trong lớp giữa các record đủ điều kiện retry. Backpressure giảm nhận mẫu thường theo nhịp và bản thưa giữ một phần mẫu mới khi áp lực cao, tính các mẫu không nhận vào loss. Không evict record đã nhận. Bảng latency chỉ dùng record có commit, nên P95 send-once thấp đi cùng số mất lớn.
