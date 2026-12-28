# Kết quả Hybrid AI đa cảm biến

Endpoint khóa là một quyết định trên mỗi lượt tại mốc tham chiếu +120 giây. Bảy lượt test gồm bốn fire thuộc bốn nhóm vật liệu và ba nuisance gồm ethanol, deodorant, hairspray. Tất cả model dùng cùng nguồn, cùng lượt, không điều chỉnh sau khi mở test.

| Phương pháp | Phát hiện fire | Báo nuisance | Precision | Recall | F1 | PR-AUC | Coverage |
|---|---:|---:|---:|---:|---:|---:|---:|
| Rule proxy | 3/4 | 0/3 | 1,000 | 0,750 | 0,857 | 1,000 | 100% |
| Logistic Regression | 4/4 | 0/3 | 1,000 | 1,000 | 1,000 | 1,000 | 100% |
| Random Forest | 4/4 | 0/3 | 1,000 | 1,000 | 1,000 | 1,000 | 100% |
| Hybrid V5 thích ứng | 4/4 | 0/3 | 1,000 | 1,000 | 1,000 | 1,000 | 100% |
| Hybrid temporal | 4/4 | 0/3 | 1,000 | 1,000 | 1,000 | 1,000 | 100% |
| Hybrid reliability bỏ lịch sử | 4/4 | 0/3 | 1,000 | 1,000 | 1,000 | 1,000 | 100% |
| Logistic chỉ nhiệt/ẩm | 2/4 | 0/3 | 1,000 | 0,500 | 0,667 | 0,884 | 100% |

Rule proxy chuẩn hóa biến thiên theo phân vị âm train và đòi tín hiệu từ hai modality. Nó là proxy native, khác ngưỡng phân tích toàn bộ nguồn trong bài báo và khác firmware An Tâm. Hybrid V5 giữ cấu trúc expert theo kênh, gate tối thiểu hai nhóm và phối tỷ trọng 0,82/0,18 giữa AI và proxy. Biến thể temporal thêm độ cũ, số node hỗ trợ và lịch sử causal vào reliability. Các mô hình được fit bằng 64 cửa sổ từ 8 lượt, có trọng số theo cặp lượt–lớp. Baseline trước thí nghiệm và trailing window chỉ dùng dữ liệu đã nhận.

Bốn anchor validation dùng Platt có regularization và chọn ngưỡng. Cả bảy phương pháp chốt ở 0,50. Brier trên test của Logistic cải thiện từ 0,080 xuống 0,050. Random Forest tăng từ 0,0002 lên 0,0065, Hybrid V5 tăng từ 0,111 lên 0,171, Hybrid temporal tăng từ 0,111 lên 0,170. Giá trị Brier thấp hơn tốt hơn. Hiệu chuẩn hiện có không cải thiện xác suất của Hybrid.

FPR sạch ở mốc +120 là 0/3, FNR Hybrid là 0/4. Khoảng Clopper–Pearson 95% của recall 4/4 là khoảng 39,8–100%, của FPR 0/3 là 0–70,8%. Các khoảng chỉ mô tả cỡ mẫu trong phòng, chưa đánh giá biến thiên qua site. Việc nhiều model cùng đạt F1 tối đa chưa cho thấy Hybrid cải thiện sạch so Random Forest hoặc Logistic. Số báo động trong nuisance là theo lượt, không quy đổi thành tỉ lệ báo cháy nhầm ngoài hiện trường.

Đo trên host một batch 24 cửa sổ qua cả bảy phương pháp, median 21,95 ms, p95 25,33 ms, CPU trung bình 21,48 ms. RSS chụp quanh lượt chấm khoảng 201,5 MB, peak working set cả tiến trình khoảng 287,9 MB và peak allocation Python trong lời gọi khoảng 61 KB. Các số này không bao gồm thời gian dựng feature, độ trễ truyền thật hoặc RAM ESP32.

[Bảng benchmark, confusion và coverage](MODEL_BENCHMARK.csv)
