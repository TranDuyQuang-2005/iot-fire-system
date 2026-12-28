# Hàng đợi trong điều kiện burst, ACK và reboot

Có 60 tổ hợp mới, gồm 5 workload, 3 budget (16/32/48 slot) và 4 chính sách dùng đúng luồng đến. Tách commit khỏi ACK ở đồng hồ mô phỏng. Khi reboot giữa commit và ACK, queue và backend dedupe giữ trạng thái, ACK đang bay mất, packet được retry với ID gốc. Chỉ đếm hồi phục theo thời điểm commit quan sát được. Kích thước 128 byte/slot là giả định. CPU Windows và peak allocation Python chỉ thuộc harness.

| Kịch bản 32 slot | FIFO mất nghiêm trọng/tổng | Giữ chỗ tĩnh mất nghiêm trọng/tổng | P95 nghiêm trọng FIFO/tĩnh | P95 thường FIFO/tĩnh |
|---|---:|---:|---:|---:|
| Burst nghiêm trọng | 16/47 | 14/51 | 48,00 / 44,00 | 46,00 / 54,30 |
| Burst thường | 3/77 | 0/83 | 33,00 / 33,45 | 46,00 / 46,00 |
| Mất mạng dài | 4/49 | 0/55 | 80,80 / 77,45 | 77,00 / 80,00 |
| ACK trễ và mất | 1/13 | 0/20 | 28,20 / 20,45 | 33,05 / 35,00 |
| Reboot giữa commit và ACK | 0/6 | 0/13 | 22,00 / 16,15 | 26,00 / 27,10 |

Ca reboot ở 32 slot có 6 ACK đang bay bị mất ở cả hai chính sách. FIFO ghi và ACK 94/100, chặn 23 commit lặp. Giữ chỗ tĩnh ghi và ACK 87/100, chặn 21 commit lặp. Không có commit trùng trong ca này. Fixture tất định được lặp và kiểm thử admission, ACK, capacity, thứ tự ưu tiên và giới hạn phục vụ kênh thường.

Frontier Pareto dùng bốn mục tiêu đồng thời trên cùng workload/budget. Mục tiêu gồm mất nghiêm trọng, tổng mất, P95 nghiêm trọng và P95 thường. Có 50/60 tổ hợp nằm trên frontier tương ứng. Thứ tự ưu tiên có ba lần liên tiếp trước khi nhường cho mẫu thường đủ điều kiện, hoặc dùng giới hạn tuổi trong cấu hình riêng. Điều đó bảo vệ lượt phục vụ khi có budget truyền, chưa định lượng starvation trong mọi chu kỳ cũng như admission drop. [Bảng Pareto](QUEUE_POLICY_PARETO_ANALYSIS.csv)
