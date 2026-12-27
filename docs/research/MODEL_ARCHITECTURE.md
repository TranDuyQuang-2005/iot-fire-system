# Kiến trúc Hybrid

1. Rule Engine V3 C++ quyết định trạng thái, cảnh báo, output và RESET. Trong nghiên cứu, trace chỉ đọc cung cấp quan sát của quyết định.
2. AI trên NIST gồm Logistic Regression, Random Forest, Extra Trees và HistGradientBoosting, dùng kênh nhiệt/ẩm/CO/CO₂. Isolation Forest trên telemetry An Tâm dùng cho bất thường không nhãn. Hai nhánh dùng mô hình riêng.
3. Lớp tin cậy đo mật độ mẫu trong 46 giây gần nhất, tỷ lệ ô hữu hạn, freshness 7 giây, trùng ID và timestamp bất nhất. Gate dưới 0,70 trả trạng thái từ chối. Chất lượng cảm biến An Tâm có cờ riêng cho endpoint, hằng số, thiếu DO và drift chưa kiểm chứng.
4. Hybrid NIST lấy cực đại giữa proxy biến thiên nhiệt/CO và điểm Logistic đã chia cho ngưỡng validation. Bản đơn giản dùng snapshot, bản temporal dùng chuỗi. Cấu hình reliability giảm trọng số nhánh AI theo chất lượng và hỗ trợ từ chối. Cấu hình đầy đủ đưa chuỗi đã lọc vào mô hình. Proxy chỉ dùng cho benchmark NIST. Phase 3 dùng trace V3 thực qua host và mô hình nhiệt/ẩm để hiển thị advisory cạnh quyết định an toàn.

Model chạy ngoại tuyến bằng CPU. Advisory gồm NONE, REVIEW hoặc UNAVAILABLE và score khi dữ liệu đủ điều kiện. Module không có cổng gửi lệnh hay ghi trạng thái sản phẩm.
