# Đề xuất F05 ở phạm vi mô phỏng

Ưu tiên đưa FIFO và giữ chỗ thích nghi vào vòng đối chứng trên bàn thử cô lập. FIFO giữ được nhiều mẫu thường hơn trong workload phối hợp. Giữ chỗ thích nghi ưu tiên sự kiện nghiêm trọng khi hàng đợi tiến đến giới hạn, đánh đổi mất thêm bản thường và chờ lâu hơn. Mô phỏng không xóa record đã nhận vào outbox rồi chưa ACK; mọi chính sách đều có thể từ chối record mới khi cạn dung lượng.

Trước bất kỳ quyết định phát hành nào cần xác định kích thước record, dung lượng NVS thực, độ bền flash, reboot khi commit/ACK, phân phối burst theo mức độ và giới hạn thời gian chờ chấp nhận được cho mỗi lớp. Ghi baseline F05 theo firmware đang dùng để đối chiếu chính xác. Kết quả hiện tại chỉ đủ để xây dựng thử nghiệm tiếp theo.
