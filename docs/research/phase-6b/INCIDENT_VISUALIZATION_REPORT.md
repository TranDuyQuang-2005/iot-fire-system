# Danh sách và biểu đồ cục bộ

Đã dựng 34 biểu đồ, mỗi cụm có thể xem nhiệt độ, độ ẩm, MQ‑2, Flame, trạng thái firmware, marker event và lệnh. Đồ thị chấm từng mẫu, giữ khoảng trống; với gap dài chỉ có dữ liệu sát hai biên. Cửa sổ lấy lại từ Phase 6A, không thu thêm. Catalog giữ ISO UTC và giờ Việt Nam UTC+7, ba phần trước/trong/sau, min/max, biến thiên, counts, cờ ngõ ra và số lần đổi theo các mẫu còn lưu.

- Event có ba cột thời gian. Mốc OccurredAt/SentAt có thể trống. CreatedAt là thời điểm backend; SensorReadings chỉ có ReceivedAt.
- Alert/command lân cận được trình bày làm ngữ cảnh. Không tự nối một lệnh gần về thời gian thành nguyên nhân của sự kiện. Duration là độ dài giữa marker, không mặc định thời gian tiếp xúc hay downtime chính xác.
- Chất lượng “đủ đối chiếu diễn biến” là có ít nhất sáu mẫu và có mẫu ở cả ba pha. Các dòng còn lại ghi thiếu. Đủ để xem không đồng nghĩa đủ để train.
- Công cụ HTML một tệp chạy offline, có lọc ngày, họ và trạng thái xem. Có multi-label, mức chắc chắn, ghi chú, tham chiếu, liên kết cùng lượt, lưu cục bộ và xuất CSV/JSON. Có thể phục hồi từ JSON bằng chính trang. CSV do trang xuất cũng được CLI nhận khi dấu vân tay cohort khớp.

Một cụm xác nhận là I123, không cần xem lại. HTML, ảnh, catalog chi tiết, template và kết quả cấp incident được bàn giao qua ZIP cục bộ. GitHub chỉ nhận HTML template không nhúng dữ liệu, mã build và báo cáo tổng hợp.
