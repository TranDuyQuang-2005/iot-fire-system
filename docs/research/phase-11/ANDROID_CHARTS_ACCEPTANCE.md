# Nghiệm thu Biểu đồ Android 1.3.2

APK release đã ký, cài qua ADB sau khi chủ dự án cho phép. Cả năm biểu đồ **PASS_REAL**, lấy mẫu production. Các tên tệp là ảnh trong thư mục evidence của gói riêng.

| Chỉ số | Hiển thị đã xem | Bằng chứng |
|---|---|---|
| Nhiệt độ | Đường và mẫu mới, °C | android-chart-start.png |
| Độ ẩm | Đường và mẫu mới, %RH | android-chart-humidity.png |
| MQ-2 Analog | ADC thô, có đoạn chạm 4095 | android-chart-mq2.png |
| Flame | Trạng thái Không phát hiện trên mẫu thu được | android-chart-flame.png |
| Tốc độ đổi nhiệt | Đồ thị theo thời gian, °C/s | android-chart-rate.png |

| Nhánh | Phạm vi và kết quả |
|---|---|
| 24 giờ, phân trang | Android thật, trang 2/3 và 500 điểm của trang |
| Timestamp, giá trị mẫu, cursor | Android thật, kéo thước chọn điểm đổi mốc và số đo; ảnh android-chart-cursor.png |
| Dữ liệu gián đoạn | Khoảng trống nhìn thấy trong chuỗi dữ liệu thật. Nguyên nhân từng khoảng chưa xác định |
| Light/Dark/System, VI/EN, chuyển tab | Android thật, lựa chọn System và VI đã được khôi phục |
| Loading, empty, và hồi phục từ lỗi tải | Hồi quy cục bộ browser với API thay thế, phản hồi thành công lấy 100 bản ghi lịch sử thật |
| Số truy vấn khi vào tab | Hồi quy cục bộ thu một request history khởi đầu. Các thao tác đổi bộ lọc/trang hợp lệ yêu cầu truy vấn riêng |
| Offline UI riêng trên điện thoại, tooltip chạm trực tiếp trên canvas | Chưa có bằng chứng Android trực tiếp cho hai nhánh này. Cursor điều khiển theo mẫu đã xác minh |

Điều khiển cursor và dữ liệu thành công được nghiệm thu riêng với kịch bản API mô phỏng. Không cấp giá trị ppm từ ADC. Không tạo sự kiện Flame để lấy ảnh. Web dùng bằng chứng Phase 10 và một lượt hồi quy chỉ cho CSS/inset và lifecycle liên quan. [Nhật ký phạm vi phát hành](PRODUCTION_RELEASE_REPORT.md)
