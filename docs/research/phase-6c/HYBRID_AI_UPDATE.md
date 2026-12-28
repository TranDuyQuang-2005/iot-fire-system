# Hybrid AI và kiểm định drift

UCI 270 dùng 3.633 phép đo train, 5.913 validation và 4.364 test, chia trước theo batch thời gian. Sáu lớp đều có đại diện trong test. Không có vector 128 đặc trưng trùng exact. Protocol cố định ngưỡng chọn trên validation và tập cảm biến thiếu. Mô hình dùng đặc trưng MOX native. Biến concentration và batch ID giữ riêng khỏi đầu vào.

| Phương pháp | Macro-F1 đủ kênh | Coverage đủ kênh | Macro-F1 thiếu 4 kênh | Coverage thiếu 4 kênh |
|---|---:|---:|---:|---:|
| Prototype biên độ | 0,208 | 85,5% | 0,203 | 85,5% |
| Extra Trees toàn bộ | 0,400 | 79,7% | — | 0% |
| Extra Trees chỉ steady | 0,375 | 93,8% | — | 0% |
| Logistic Regression từng kênh | 0,314 | 78,8% | 0,291 | 84,6% |
| Hybrid | 0,407 | 79,0% | 0,290 | 84,8% |

Hybrid đủ kênh có macro precision/recall 0,489/0,391, AP 0,568, PR-AUC 0,567, ROC-AUC 0,847 trên phần được chấm, FPR 0,079 và FNR 0,609 one-vs-rest với abstention tính là bỏ lỡ lớp thực. Đây là phân lớp sáu chất đã đưa vào buồng. Không có lớp môi trường nền nên tỷ lệ trên không đo báo cháy nhầm. Khi bỏ 8 kênh, Hybrid F1 0,329 và coverage 76,6%, thấp hơn ở độ phủ và F1 so đủ kênh. Kết quả 4 và 8 kênh dùng hai cấu hình mất khác nhau, không so như một đường đáp ứng theo số kênh. Mất toàn bộ trả UNKNOWN.

Mức tăng 0,007 F1 đủ kênh so Extra Trees nhỏ và có biến động theo batch. Với mất 4 kênh, đích Hybrid thấp hơn ensemble logistic, nên chưa có căn cứ chọn Hybrid làm mô hình mặc định. Feature EMA gồm toàn đoạn đo. Việc chỉ dùng steady giảm F1 nhưng tăng coverage trong protocol này, không suy ra lợi ích causal của early warning.

Trên host, 64 phép đo qua toàn bộ phương pháp ở điều kiện đủ kênh mất median 13,08 ms, p95 14,62 ms và CPU trung bình 13,67 ms. Python allocation peak khoảng 274 KB, chưa đo RSS đầy đủ hay triển khai trên ESP32.

[Bảng metrics](MODEL_BENCHMARK_UPDATE.csv) · [Định nghĩa protocol](AI_EXPERIMENT_PROTOCOL.md)
