# Tập đánh giá giữ riêng

UCI 270 đo trong cùng một hệ thống lab UCSD qua các batch thời gian. Tách ba batch cuối trước khi đọc giá trị test kiểm tra drift theo thời gian. Đây là kiểm định ngoài các batch huấn luyện, vẫn dùng cùng nền tảng đo và địa điểm. Macro-F1 Hybrid đủ cảm biến theo batch 8/9/10 lần lượt 0,288 / 0,562 / 0,395. Batch 10 chiếm 3.600/4.364 phép đo. Điểm gộp có thể che biến động giữa ngày và lớp. Bản bàn giao chứa confusion matrix theo batch với cột UNKNOWN, coverage, độ trễ, AP và AUC trên phép đo được chấm.

Không có đánh giá field fire mới, không có negative exposure độc lập trên An Tâm và không có nguồn mới phù hợp để kiểm định chuyển miền fire. Feature của UCI 270 tổng hợp cả lượt, không cho phép tính detection delay hoặc early-warning lead time. Giữ các báo cáo cũ của FR4019, NIST/EN‑54 và UCI 309 ở protocol tương ứng.
