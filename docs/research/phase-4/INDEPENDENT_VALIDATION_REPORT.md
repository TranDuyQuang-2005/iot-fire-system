# Kiểm định EN‑54 đã khóa

Manifest được lưu trước khi đọc kết quả hai cohort. Large Scale 3 có 23 lượt gốc, trong đó ba lượt bị loại khỏi phân tích chính theo quy tắc khóa cho prefix trùng có nhãn mâu thuẫn. Tập chính có 20 lượt, gồm 10 fire và 10 nuisance. Bảng dự báo nominal giữ đầy đủ 23 lượt. Không phát hiện trùng prefix với tập phát triển trong Large Scale 3 theo phép kiểm exact đã đăng ký.

| Phương pháp | F1 sạch | AP sạch | FP/10 | FN/10 | Coverage sạch | F1 lỗi phối hợp | Coverage phối hợp | Fire abstain phối hợp |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Proxy | 0,364 | 0,499 | 8 | 6 | 100% | 0,316 | 100% | 0 |
| RF | 0,621 | 0,461 | 10 | 1 | 100% | 0,560 | 100% | 0 |
| V1 | 0,571 | 0,494 | 10 | 2 | 100% | 0,692 | 100% | 0 |
| V1 + gate | 0,640 | 0,524 | 7 | 2 | 90% | 0,000 | 0% | 10 |
| V2 | 0,667 | 0,482 | 10 | 0 | 100% | 0,500 | 100% | 0 |
| V3 | 0,556 | 0,635 | 3 | 5 | 100% | 0,750 | 100% | 0 |
| V4 | 0,636 | 0,782 | 5 | 3 | 90% | 0,000 | 0% | 10 |
| V5 đã đăng ký | 0,615 | 0,773 | 8 | 2 | 100% | 0,609 | 100% | 0 |
| V6 | 0,667 | 0,692 | 8 | 1 | 100% | 0,609 | 100% | 0 |

AP là average precision trên các lượt có điểm. `ROBUSTNESS_BENCHMARK.csv` giữ Precision, Recall, ROC-AUC, FPR, FNR, Brier, confusion matrix và metric riêng nhóm được chấp nhận. F1 V5 sạch có khoảng bootstrap phân tầng theo lượt **0,435–0,741**, phối hợp **0,381–0,770**. Brier sạch của V2/V3 lần lượt 0,281/0,259. Trên nominal 23 lượt, V5/RF sạch có F1 0,645/0,581, cho thấy kết luận nhạy với quy tắc duplicate. Kết quả V3 hoặc V6 cao hơn trong một số điều kiện không thay cấu hình chính đã khóa.

Toàn bộ phương pháp trả UNKNOWN ở 33 lượt Small Scale, gồm 16 fire. Cách hiểu `mSeconds` theo protocol chỉ cho 7,57–19,75 giây mỗi lượt. Coverage 0% là thất bại điều kiện đánh giá thời gian, nên giữ BLOCKED cho hiệu năng khác site. Không quy đổi lại sau khi mở dữ liệu.

Trên Large Scale 3, đo cả trích xuất đặc trưng và chấm chín phương pháp cho từng lượt/biến thể. Wall P50/P95 21,35/28,56 ms. CPU process P50/P95 15,625/31,25 ms theo độ phân giải đồng hồ Windows. Pickle 50.134 byte, một mẫu đo tracemalloc 61.694 byte. Số này thuộc host nghiên cứu.
