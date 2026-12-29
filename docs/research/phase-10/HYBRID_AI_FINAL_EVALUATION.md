# Hybrid Rule-based + AI

| Nguồn và endpoint | Kết quả chính | Giới hạn |
|---|---|---|
| NIST TN1947 | 72 run G1–G4 cho fit/hiệu chỉnh/chọn ngưỡng trong Phase 5, giữ G5 theo protocol cũ | Site và clock khác An Tâm |
| EN54 | 98 lượt đã audit. Large Scale 3 có 20 lượt theo campaign. Phase 4 V5 coverage 100% ở lỗi phối hợp, gate toàn cục 0% | Chưa xác minh mSeconds của Small Scale |
| FR4019 | 8 run test mới của Phase 5. F1 sạch 0,500 Hybrid, 0,667 RF và V5-style. Lỗi phối hợp có 8/8 quyết định và 0/4 fire | Transfer không ủng hộ ưu thế Hybrid |
| UCI 309 | 36 run giữ riêng, RF F1 0,892, Hybrid 0,866. Mất ba kênh Hybrid vẫn có 100% coverage | Phân biệt pha giải phóng khí native TGS |
| UCI 270 | 4.364 phép đo theo 3 batch thời gian riêng, Hybrid macro-F1 0,407. Thiếu 4 kênh còn 0,290 và coverage 84,8% | Phân loại 6 chất khí, không có lớp cháy field |
| Mendeley Phase 7 | 19 lượt / 1 phòng, 7 test. Full Hybrid F1 1,000; bỏ PM 4/4 xuống 2/4 fire. Trễ hoặc mất gói cả 7 UNKNOWN | Endpoint +120 s từ annotation, thiếu onset vật lý |
| Mendeley Phase 8 | Trên cùng 7 lượt đã mở, COMMON_SENSOR F1 0,889. Khi trễ Hybrid tăng coverage 0/7 → 7/7, 4/4 fire, 1/3 nuisance. Mất gói kéo dài vẫn 7 UNKNOWN | Thăm dò, không thêm holdout độc lập |
| AN_TAM_REAL_V4 | 5.675 frame, 5.672 ở 4095. Native đồng thuận 3/3 frame WARNING trong một lượt thử gas I123 | Weak agreement, không có fire/negative exposure xác nhận độc lập |

Bảng AI_BENCHMARK_MASTER.csv giữ phương pháp, phạm vi test, endpoint và link theo dòng. Không xếp hạng F1 của source khác nhiệm vụ. Không huấn luyện hoặc mở test mới trong Phase 9. [Metrics](../phase-9/AI_BENCHMARK_MASTER.csv)

## Đối chứng và phạm vi vận hành

Benchmark giữ Logistic Regression, Random Forest, Isolation Forest, rule-only, AI-only và Hybrid khi giao thức nguồn có các đối chứng đó. Bảng theo dòng giữ Precision, Recall, F1, PR-AUC, coverage, false positive, false negative và số positive UNKNOWN nếu nguồn báo. So sánh cặp dùng cùng tập thử và endpoint. Missing sensor, trễ và burst loss được ghi riêng. Shadow Mode cần dữ liệu mới có nhãn dương và âm độc lập. [Benchmark](FINAL_BENCHMARK_COMPARISON.csv) · [Gate](../phase-9/AI_DEPLOYMENT_READINESS.md)
