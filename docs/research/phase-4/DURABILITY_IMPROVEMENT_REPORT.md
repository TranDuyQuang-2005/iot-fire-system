# Độ bền giao nhận, giới hạn và kết quả

Ở workload 40 slot/66 tick, giữ chỗ thích nghi giảm mất nghiêm trọng **9/30 xuống 3/30** so với FIFO. Tổng mất **27/95 lên 33/95**, P95 **66,00 lên 74,95 tick**. Cả hai đạt 40 slot, tương đương 5.120 byte theo mô hình. Cả hai có 6 retry commit trùng đã bị chặn, 0 commit trùng và 0 record còn chờ khi dừng mô phỏng. ACK ghi nhận 68 và 62 record tương ứng.

Watermark đánh dấu gói cũ hoặc đến sai thứ tự ở nhánh realtime theo seq từng thiết bị. Archive giữ các commit có ID riêng để replay offline trong giới hạn thời gian đến. P95 tính theo thời điểm commit, còn ACK bị mất gây retry. Tick và cấp phát heap Python không phải số đo ESP32. Baseline Phase 3 mất 55/95 thuộc schedule lưu trữ khác, vì vậy so sánh định lượng Phase 4 chỉ dùng workload ghép trong bảng [chính sách](QUEUE_POLICY_COMPARISON.md).

Ở chuỗi đẩy trace Twin qua queue mô phỏng, FIFO mất hai record nghiêm trọng và giữ chỗ thích nghi không mất record nghiêm trọng trong năm kịch bản đã dùng. Các record được tạo từ trạng thái và frame đã ghi, kích thước hàng đợi giả định 12 slot.
