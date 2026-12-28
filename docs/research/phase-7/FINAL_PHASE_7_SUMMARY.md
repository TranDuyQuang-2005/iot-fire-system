# Tổng kết Phase 7

Hai tệp Mendeley tải sẵn đã xác minh từ Downloads và sao chép đúng byte sang ổ E. Dữ liệu có một site và chín node. 19 lượt curated ghép 1:1 với CSV gốc, gồm 12 fire và 7 nuisance. Có thêm một đoạn Cable chỉ ở CSV gốc, nằm ngoài benchmark. Bảng bài báo báo 18, chênh do số đoạn ethanol trong CSV.

Tập test theo lượt được khóa trước tối ưu. Tại +120 giây sau mốc annotation, Logistic, Random Forest và hai Hybrid đều đạt 4/4 fire, 0/3 nuisance và F1 1,000. Bỏ PM giảm Hybrid xuống 2/4 fire. Gói trùng sau dedup không đổi dự đoán. Lỗi mất gói hoặc trễ làm cả bảy lượt abstain tại endpoint; với lỗi phối hợp, một nuisance phát ALERT trong cửa sổ sau đó.

Ground truth đủ cho pilot phân biệt điều kiện thực nghiệm trong phòng. Chưa có onset vật lý độc lập cho đánh giá dự báo cháy sớm, chưa có cohort đa site và chưa có nối cảm biến phù hợp để kiểm định toàn mô hình trên An Tâm. Phép chiếu T/RH lên Twin qua bốn fixture là nghiên cứu offline. Kiểm tra clock FR4019 cho thấy không có cohort cân bằng đáp ứng nền trước thử nghiệm của model Phase 7.

Gói bàn giao có artifact model, bảng dự đoán, biểu đồ, log, lock và dữ liệu kiểm toán. Hai CSV lớn được giữ cục bộ và tham chiếu qua hash trong manifest. [Điều kiện còn mở](REMAINING_ISSUES.md)
