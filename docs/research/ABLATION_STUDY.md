# Ablation

Ở 120 giây, F1 sạch lần lượt là 0,444 (proxy), 0,762 (RF), 0,690 (Hybrid đơn giản), 0,655 (temporal), 0,655 (reliability) và 0,655 (đầy đủ). Hybrid temporal không cải thiện trên sạch so với Hybrid đơn giản. Hai cấu hình gate ngang temporal ở điều kiện sạch. Với cùng họ Logistic, mỗi bộ đặc trưng được fit và đặt ngưỡng riêng theo cùng protocol.

| Điều kiện 120 giây | RF F1 | Hybrid temporal F1 | Hybrid đầy đủ F1 | Coverage đầy đủ |
|---|---:|---:|---:|---:|
| Sạch | 0,762 | 0,655 | 0,655 | 100% |
| Lỗi phối hợp | 0,400 | 0,667 | 0,000 | 0% |

Lỗi phối hợp làm RF tăng số bỏ sót từ 8 lên 17/24. Temporal vẫn dự báo đủ lượt và báo nhầm 16/48. Hybrid đầy đủ từ chối 72/72, trong đó có cả 24 lượt fire. Coverage và confusion counts phải xem cùng nhau. Chi tiết 35 phép so ghép điều kiện ở `evidence/integrated/INTEGRATED_ABLATION.csv`. Ablation bỏ ADC An Tâm riêng được báo trong [chất lượng dữ liệu](DATA_QUALITY_REPORT.md).
