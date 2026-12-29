# CHARTS ROOT CAUSE AND ACCEPTANCE

## Phát hành An Tâm 1.3.1

Dữ liệu Supabase có 100 mẫu thật cho ESP32_001. Chromium staging dùng bản ghi này, tuyến mạng được cô lập. Trước sửa đã vẽ năm biểu đồ trong lần chạy sạch, nhưng tạo hai yêu cầu history cùng lúc. Không tái hiện được trường hợp trống trên thiết bị của chủ, nên nguyên nhân chính xác của ca đó còn mở.

Sau sửa còn một yêu cầu đầu tiên, chart dọn theo vòng đời canvas, có retry và dùng mẫu gần nhất thật khi phù hợp. Năm chỉ số là nhiệt độ, độ ẩm, MQ-2 AO, Flame và tốc độ nhiệt. Trục theo giờ ứng dụng. Mẫu thiếu tạo khoảng đứt. Min, max và trung bình chỉ tính theo các mẫu hợp lệ đang hiển thị.

Kiểm staging desktop/mobile PASS_STAGING với 100 mẫu thật. Có ảnh trước/sau, đo canvas, chọn 24 giờ, tab lại, tra mẫu bằng bàn phím, empty và phục hồi API. Android 1.3.1. Android 1.3.1 (7) đã xác minh bằng ADB. Chủ xác nhận hiển thị. Ảnh trên máy thật có bộ lọc 24 giờ, Nhiệt độ, 500 mẫu trang 1/2, đường biểu đồ và thời điểm mẫu cuối. Lượt đầu trong bảo trì báo lỗi tải; kiểm tra lại có Internet đã đạt. Web production. Phiên live đã đăng nhập thấy năm biểu đồ, mốc dữ liệu trực tiếp, yêu cầu 24 giờ HTTP 200 và 475 mẫu trong lượt đầu, 500 mẫu khi có dữ liệu mới.
