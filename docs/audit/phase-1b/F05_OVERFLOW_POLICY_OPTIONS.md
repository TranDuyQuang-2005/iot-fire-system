# F05 · Phương án khi lưu trữ đầy

| Phương án | Được | Đánh đổi và căn cứ cần |
|---|---|---|
| FIFO, không eviction như V3 | Bảo toàn event đã commit, rule local hoạt động độc lập. | Khi hai hàng đợi đầy không bảo đảm giữ event đến sau, kể cả sự kiện cháy. Đo burst length và pressure theo loại. |
| Giữ quota dành sự kiện nghiêm trọng | Có khả năng ghi nhận event nghiêm trọng ở đuôi burst khi quota còn chỗ. | Giảm slot chung, cần định nghĩa severity và hành vi khi quota cũng đầy; phải giữ ID/order và ghi số liệu per class. |
| Tăng capacity trong tài nguyên hiện có | Giảm áp lực cho burst hữu hạn. | Phải đo free entries, RAM, flash GC, wear, latency và khả năng rollback. Partition và số slot giữ nguyên đến lúc chủ dự án duyệt. |

Kiến nghị tiếp tục cấu hình FIFO hiện có trong lúc thu HW-06. Xem quota nếu có bằng chứng event ít nghiêm trọng lấn chỗ của event fire, hoặc mở capacity nếu dung lượng/latency cho phép. Cả hai phương án thay đổi cần chủ dự án phê duyệt. Phase 1B giữ nguyên retention.
