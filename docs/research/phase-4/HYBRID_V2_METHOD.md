# Các cấu hình Hybrid theo miền EN‑54

Proxy dùng biến thiên của tối đa bốn nhóm MOX, CO, CO₂ và PID so với phân vị 90 từ nuisance fit. RF dùng 48 cây trên đặc trưng xu hướng. V1 là đối chứng cùng họ Phase 3, dùng cực đại giữa proxy và Logistic hai đặc trưng. V1 có gate yêu cầu đủ cả bốn nhóm và độ lấp đầy cửa sổ.

| Cấu hình | Thành phần mới |
|---|---|
| V2 | 80% điểm RF, 20% proxy |
| V3 | V2 qua sigmoid fit trên nhóm calibration riêng |
| V4 | Expert Logistic theo từng kênh, hợp nhất theo nhóm và chất lượng, yêu cầu bốn nhóm |
| V5 | Cấu hình chính được chốt trước. Fallback nếu còn ít nhất hai nhóm tin cậy |
| V6 | Kết hợp V5 ở 120 giây với điểm ở mốc 60 và 90 giây nếu đủ dữ liệu |

Các model này chỉ dùng đặc trưng EN‑54. Rule V3 thực được replay trong Twin bằng đúng C++ firmware. Mô-đun tư vấn chỉ xuất ALERT, NO_ALERT hoặc UNKNOWN. UNKNOWN giữ riêng khi đánh giá.
