# Risk–coverage

Chấm cả toàn tập lẫn các lượt được dự báo. UNKNOWN là trạng thái ứng dụng riêng. Với mục đích tính F1 toàn tập, lượt không tư vấn không tạo alert. Fire bị từ chối tính FN trong bảng toàn tập và cũng được đếm ở cột unknown_fire. Risk có điều kiện là (FP + FN) chia số lượt được chấp nhận. AP, ROC-AUC và Brier chỉ báo khi có đủ dữ liệu theo định nghĩa từng metric.

V5 trên Large Scale 3 phối hợp có coverage 100% và selective risk 0,45 tại cấu hình khóa. Lọc hậu nghiệm tại mức confidence 0,50 giảm coverage xuống 90% và risk tăng lên 0,50. Từ 0,65 trở lên không còn lượt được chấm. Trên sạch, confidence từ 0 đến 0,90 giữ coverage 100% và risk 0,50. Số chấm không chứng minh rằng confidence hiện tại sắp xếp tốt sai số. Đường risk–coverage và bảng calibration trong gói chỉ dùng phân tích, không được dùng đặt lại ngưỡng đã khóa.
