# Kiểm định độc lập Hybrid

| Cohort đã biết | Quy mô, endpoint | Kết quả kế thừa và kết luận |
|---|---|---|
| NIST TN1947 | 72 run G1–G4 tham gia chọn/hiệu chỉnh. G5 đã có protocol Phase 5 | Site khác, nhãn điều kiện thử, không dùng onset cháy vật lý |
| EN54 | Audit 98 lượt, Large Scale 3 có 20 lượt theo campaign | Coverage V5 100% trong lỗi phối hợp ở ca đã công bố. Gate toàn cục 0%. Clock Small Scale chưa phân giải |
| FR4019 | 8 lượt test ngoài Phase 5 | F1 sạch Hybrid 0,500, RF và V5-style 0,667. Lỗi phối hợp đưa ra 8/8 quyết định với 0/4 fire |
| UCI 309 | 36 lượt holdout, pha xả khí trên MOX native | RF F1 0,892, Hybrid 0,866. Coverage 100% ở phép mất 3 kênh được báo |
| UCI 270 | 4.364 phép đo từ 3 batch thời gian giữ riêng | Hybrid macro-F1 0,407. Thiếu 4 kênh còn 0,290, coverage 84,8%. Nhiệm vụ phân loại khí |
| Mendeley | 19 lượt, một phòng. 7 lượt test Phase 7 đã mở | Phase 8 COMMON_SENSOR F1 0,889. Trễ có 7/7 quyết định, 4/4 fire và 1/3 nuisance bị báo fire theo bảng kế thừa. Mất gói dài UNKNOWN 7/7 |
| AN_TAM_REAL / AN_TAM_NATIVE | In-house, MQ‑2 ADC, nhiệt/ẩm, Flame, cảnh báo rule | 5.675 frame V4, 5.672 đọc 4095. Đồng thuận 3/3 frame WARNING trong một lượt gas, không thay được nhãn độc lập |

Các chỉ số precision, recall, F1, PR-AUC, FPR/FNR, coverage và UNKNOWN được giữ theo từng endpoint và đối chứng Logistic Regression, Random Forest, Isolation Forest, rule-only, AI-only, Hybrid, COMMON_SENSOR hoặc FULL_SENSOR trong benchmark gốc. Ablation PM, missing channel, delayed, burst loss là phép thử riêng. Không tổng hợp F1 qua các nhiệm vụ khác nhau. [Benchmark Phase 10](../phase-10/FINAL_BENCHMARK_COMPARISON.csv) · [Model lock](../phase-8/MODEL_LOCK.json)

## Sàng lọc cohort mới

- NIST TN 1784 có thử cháy và nuisance vật lý. Nguồn công khai xác nhận thiết kế, nhưng chưa xác minh được truy cập time series theo lượt, quyền sử dụng tập dữ liệu và mapping kênh/đơn vị tương thích trước khi khóa phân tích. [NIST TN 1784](https://doi.org/10.6028/NIST.TN.1784)
- NIST TN 2305 đo nhiệt độ, độ ẩm và aerosol trong bếp thử. Phạm vi nuisance của tài liệu thiếu cohort fire dương ghép phù hợp với endpoint. [NIST TN 2305](https://doi.org/10.6028/NIST.TN.2305)
- Nazir có tám lượt controlled fire, thiếu negative nuisance độc lập theo mô tả. Mendeley đã mở là cohort cũ. Dataset mô phỏng có thể kiểm logic nhưng không đáp ứng ground truth vật lý. [Danh mục Nazir](https://zuscholars.zu.ac.ae/datasets/1/) · [Danh mục đã rà](../phase-9/DATASET_MASTER_CATALOG.csv)

## Protocol cho lần mở dữ liệu đầu tiên

1. Xác minh giấy phép và mã từng run/site, đối chiếu manifest cũ để ngăn trùng và leakage.
2. Ghi nhãn do nguồn cung cấp, mốc tham chiếu độc lập, dương/âm, đơn vị và cách căn cửa sổ trước khi xem dự báo.
3. Khóa hash model, threshold, feature mapping và chính sách UNKNOWN. Duy trì phân tách run/site, loại kênh thiếu theo protocol. Giữ nguyên baseline.
4. Báo confusion matrix, positive UNKNOWN, coverage/risk, precision/recall/F1/PR-AUC khi tính được và khoảng tin cậy theo cụm run nếu mẫu cho phép. Công bố cả kết quả âm và dương.

Chưa có cohort độc lập mới đủ điều kiện. Giữ AI advisory ngoại tuyến.
