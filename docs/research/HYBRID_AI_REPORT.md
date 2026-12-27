# Kết quả Hybrid AI

| Phương pháp, sạch 120 giây | F1 | PR-AUC | FP / 48 | FN / 24 |
|---|---:|---:|---:|---:|
| Proxy Rule | 0,444 | 0,399 | 11 | 14 |
| Logistic Regression | 0,681 | 0,781 | 7 | 8 |
| Random Forest | 0,762 | 0,820 | 2 | 8 |
| Extra Trees | 0,605 | 0,709 | 6 | 11 |
| HistGradientBoosting | 0,583 | 0,573 | 10 | 10 |
| Hybrid đơn giản | 0,690 | 0,763 | 14 | 4 |
| Hybrid temporal, reliability và đầy đủ | 0,655 | 0,644 | 15 | 5 |

Nhóm phát triển NIST G1–G4 có 72 lượt. Ở 120 giây, RF có F1 cao nhất, còn Hybrid đơn giản có ít FN hơn và nhiều FP hơn RF. RF inference p95 theo fold 6,90–8,52 ms, footprint pickle 55,4–64,2 kB và tracemalloc khoảng 127–150 kB. Logistic p95 0,79–1,14 ms và Brier 0,160, RF có Brier 0,161 trên sạch 120 giây. Brier là điểm tổng hợp, chưa xác thực calibration hiện trường. Số liệu bốn nhóm và hiệu năng chi tiết ở [benchmark](MODEL_BENCHMARK.csv) và `evidence/hybrid`.

Bảng `evidence/hybrid/CALIBRATION_BINS.csv` bổ sung tần suất nhãn và xác suất trung bình theo năm khoảng xác suất cho mỗi AI. Diễn giải theo số lượt trong từng khoảng.

Holdout G5 kế thừa riêng gồm 18 lượt. F1 proxy 0,667, Logistic 0,286, RF 0,522, Hybrid 0,667. PR-AUC proxy 0,742, Hybrid 0,768. Hai cấu hình báo nhầm 2/12 nuisance. G5 vẫn đóng trong đợt mới. Kết quả mới là phân loại điều kiện thí nghiệm ngoại miền. Hiệu quả dự báo sớm trên An Tâm chưa được xác minh.
