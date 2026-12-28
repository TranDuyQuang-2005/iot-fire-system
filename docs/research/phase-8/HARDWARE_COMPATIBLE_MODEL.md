# Mô hình tương thích đầu vào phần cứng

COMMON_SENSOR là Logistic Regression dùng baseline causal, delta, spread, slope, persistence và missingness của T/RH. FULL_SENSOR dùng cùng cấu trúc trên 10 kênh nghiên cứu gốc. Adaptive Hybrid thêm rule proxy 15% và dùng nhánh nhiệt/ẩm nếu các modality của full không đủ. Chọn ngưỡng 0,50 cho cả ba từ validation khóa. Model học trên 320 cửa sổ sau can thiệp mask/loss từ tám lượt, không tăng số đơn vị độc lập.

Tại +120 giây trên bảy lượt cũ, chỉ T/RH Phase 7 đạt F1 0,667, 2/4 fire và 0/3 nuisance. Candidate Phase 8 T/RH đạt F1 0,889, 4/4 fire và 1/3 nuisance. Adaptive Full và Hybrid cũng đạt 0,889 trên lượt sạch, dưới đối chứng đầy đủ Phase 7 đạt 1,000. Kết quả này không xác nhận chỉ T/RH là đủ cho phát hiện cháy An Tâm. Mô hình cần dữ liệu nền trước marker trong lab. Hiệu chuẩn, vị trí sensor và giao thức streaming liên tục chưa được kiểm ở một vị trí khác.

AN_TAM_NATIVE được chạy thẳng từ đầu vào sẵn có và làm sensor diagnostics, không có bộ phân lớp cháy được fit. [COMMON_SENSOR metrics](COMMON_SENSOR_BENCHMARK.csv) · [Native](AN_TAM_NATIVE_MODEL_REPORT.md)
