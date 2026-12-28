# Chia dữ liệu và chống rò rỉ

Không chia ngẫu nhiên mẫu liền nhau. Nhóm phiên nghiên cứu tách theo gap >60 giây hoặc uptime giảm >10 giây. Không coi nhóm này là boot ID xác thực. Cả lượt thử khí nằm trong phiên 12, giữ riêng để mô tả. Phiên 1–8 fit, 9–11 đặt cảnh báo trên nền validation, trước các biên loại 300 giây ở phía trước. Dòng thô đủ biên 919 fit, 167 validation và 4.532 held session. Dòng NORMAL quanh cụm safety/gas/sensor lỗi bị loại khỏi fit/validation. Cấu hình IF so khớp hàng dùng cùng mask đủ sensor khi fit và calibration.

Giá trị đặc trưng chỉ lấy từ mẫu hiện tại hoặc quá khứ trong cùng phiên. Median nền AO 120 giây dùng cửa sổ đóng trái, không chứa mẫu hiện tại. Không dùng state, event hay lệnh làm input. Không dùng cờ phiên bản, boot suy luận, ID hoặc incident label trong model. Biến `firmware WARNING` chỉ nằm ở bảng metric. Có khả năng firmware dùng chính AO để tạo state, nên kết quả proxy không phải kiểm định gas độc lập. Cả record đến và state có thể cùng gói backend.

Protocol ghi trước suy luận và không chọn ngưỡng bằng nhãn của phiên 12. Đặc điểm ba mẫu thấp đã được quan sát lúc thiết kế để phục vụ câu hỏi ablation. Báo kết quả **exploratory**, không dùng như test mù. Không gộp thêm G5, EN‑54 hoặc FR4019, không thay metric đã khóa của các Phase trước.
