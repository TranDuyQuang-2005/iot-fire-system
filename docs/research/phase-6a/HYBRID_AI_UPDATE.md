# Cập nhật Hybrid và benchmark

Phase 6A dùng mô hình anomaly cho nguồn thực đơn thiết bị. Phase 2B–5 được giữ với chính dữ liệu và protocol ban đầu. Không chuyển model khí NIST/EN‑54 hay phân loại nhiệt/ẩm FR4019 lên các đầu vào ESP32 chưa tương thích.

Proxy AO dùng ngưỡng đọc từ baseline firmware cho đối chứng về sự trùng khớp cùng frame. Đường temporal dùng median AO đã nhận trong 120 giây trước mẫu và ngưỡng độ giảm bằng một nửa dải ADC. Hybrid ghép điểm độ giảm và nhiệt/ẩm qua cực đại khi nhánh có dữ liệu, tách UNKNOWN khi cả hai vắng. Cấu hình này là nghiên cứu ngoại tuyến, không nối với điều khiển.

Trong 40 dòng metric có precision, recall, F1, AP/PR‑AUC, FPR/FNR, coverage và confusion matrix. AP tích lũy và PR‑AUC hình thang giữ cột riêng. Với UNKNOWN, các dòng WARNING chưa báo vẫn tính miss trong bảng toàn phiên. IF nhiệt/ẩm có precision/recall 0 trên nhãn cùng frame, AP khoảng 0,00121. Nhánh AO temporal có AP và PR‑AUC 1,000 trên ba mẫu thấp thuộc một lượt. Hybrid giữ Recall 1,000 trong cấu hình gốc nhưng precision là 3/56 = 0,0536. Đây là metric **đối chiếu firmware**.

Đo mẫu 50 lần cho mỗi IF. Wall P95 khoảng 6,31–6,64 ms/lần, CPU khoảng 5,31–5,94 ms/lần theo đồng hồ Windows. Peak Python traced 150–171 kB, không đo toàn bộ RSS hay ESP32 RAM. Không tính thời gian build đặc trưng. Cấu hình, seed và bảng scoring nằm trong gói. Độ lặp quan sát của gas vẫn là một phiên, nên chưa fit supervised RF/Logistic/XGBoost và chưa đánh giá early warning.
