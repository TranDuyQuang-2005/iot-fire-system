# Hybrid nhiệt–ẩm theo kênh

NIST TN1947 và FR4019 có nhiệt độ °C, độ ẩm tương đối %. Cửa sổ causal đọc đến t=120 s của đồng hồ từng test. Mỗi cảm biến dùng median 0–19 s làm tham chiếu, năm thống kê trên 35 s gần nhất. Chuẩn hóa biến thiên bằng 2°C hoặc 5 điểm phần trăm tương đối, cắt feature ở ±25. Chỉ số này là feature riêng trong nghiên cứu, không có ý nghĩa ngưỡng điều khiển.

Giữ bốn đối chứng cùng miền và cùng thời gian chấm. Proxy dựa trên mức biến thiên so với nuisance G1–G2. RF dùng hai kênh. Đối chứng theo kiến trúc V5 ghép logistic theo kênh và proxy, được fit riêng bằng TN1947. Trọng số V5 của EN‑54 không tương thích kênh đầu vào. Ứng viên Phase 5 thử ba cấu hình gồm fallback theo kênh, sigmoid calibration, và sigmoid với smoothing giữa mốc 90/120 s. Ngưỡng và sàn confidence chỉ dùng G4.

Kiểm tra giá trị vật lý hợp lệ, đếm mẫu nền và gần hạn, bỏ gói đến sau hạn, loại clock bất nhất và từ chối tín hiệu hằng kéo dài trong nhánh reliability. Khi còn một kênh, dùng expert của kênh đó với mức confidence giảm. Khi không còn kênh đủ điều kiện trả UNKNOWN. AI chỉ trả projection cạnh trace V3 trong harness.
