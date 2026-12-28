# Risk–coverage và calibration

Đếm riêng mọi lượt được chấm và mọi lượt từ chối. UNKNOWN là trạng thái rõ ràng. F1 toàn tập quy ước một lượt fire bị từ chối là một FN, và cột unknown_fire vẫn lưu riêng. Risk có điều kiện bằng lỗi chia số lượt được chấm. AP, ROC‑AUC và PR‑AUC hình thang chỉ tính trên điểm hợp lệ có đủ hai lớp. Hai công thức PR được ghi ở hai cột riêng.

Phase 5 sạch có risk 0,50 với 8/8 lượt. Lọc sau đánh giá ở confidence 0,75 còn 7/8 lượt, risk 3/7. Với lỗi phối hợp, risk 0,50 tại coverage 8/8, sàn 0,50 làm mất cả tám lượt. Với lỗi giá trị nhiệt không hợp lệ, mô hình chấm 7/8, có một fire từ chối. Confidence đang đo chất lượng dữ liệu và số kênh, không có bằng chứng là xác suất dự báo đúng. Gói lưu bảng bin, AP, Brier, ROC và khoảng theo lượt. Các điểm hậu nghiệm không thay freeze.
