# Tối ưu mô hình và ngưỡng

Large Scale 1 fit 19 lượt. Large Scale 2 có 19 đại diện sau khử trùng, tách calibration và threshold bằng thứ tự cố định trong từng lớp. Không fit lại khi chốt. Logistic dùng RobustScaler và class weight balanced; RF cố định độ sâu 4. Imputation chỉ nằm trong baseline và expert trong phạm vi các feature đã đủ điều kiện. Không điền tín hiệu MQ‑2 cho dữ liệu thật.

Ngưỡng lựa chọn từ 0,25–0,75 theo chi phí 3 FN + FP + 0,25 UNKNOWN, trọng số 70% sạch và 30% phối hợp lỗi. Tie-break theo F1 sạch rồi ngưỡng lớn hơn. Model dùng CPU, trọng số ngẫu nhiên khóa seed 41027. [Thông số khóa](LOCKED_EVALUATION_MANIFEST.json)

Tối ưu này ưu tiên giảm bỏ sót, nên số báo nhầm trên cohort độc lập có thể cao. Bảng calibration, Brier và resource log giữ riêng cho phân tích. Báo cáo kết quả [kiểm định độc lập](INDEPENDENT_VALIDATION_REPORT.md).
