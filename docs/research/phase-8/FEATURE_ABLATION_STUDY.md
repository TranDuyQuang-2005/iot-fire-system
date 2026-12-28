# Ablation Phase 8

| Điều kiện so theo bảy lượt đã mở | Hybrid Phase 7 | Hybrid Phase 8 |
|---|---|---|
| Đủ kênh | 4 TP, 0 FP, F1 1,000 | 4 TP, 1 FP, F1 0,889 |
| Bỏ PM | 2 TP, 0 FP, F1 0,667 | 3 TP, 1 FP, F1 0,750 |
| Bỏ CO, CO₂, H₂ | 4 TP, 0 FP | 4 TP, 0 FP |
| Bỏ UV | 4 TP, 0 FP | 4 TP, 1 FP |
| Mất toàn bộ | 7 UNKNOWN | 7 UNKNOWN |

Với candidate T/RH, chỉ bỏ ẩm cho 4/4 fire và 2/3 nuisance UNKNOWN. Chỉ bỏ nhiệt cho 1 TP, 2 FN đã chấm, 1 fire UNKNOWN và 2 nuisance UNKNOWN. So với 4 TP sạch, nhiệt độ có đóng góp quan trọng tới độ nhạy của cấu hình chỉ T/RH trong phép thử này.

Các thử nghiệm thầm lặng giữ giá trị thật của kênh còn lại và mask của kênh bị bỏ. Không tối ưu runtime theo test. Hoán vị trên train tách khỏi bảng ablation, dùng chính các lượt đã fit để giải thích tác động feature, không báo như kết quả held-out. [Benchmark](ROBUSTNESS_BENCHMARK.csv)
