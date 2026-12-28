# MQ‑2 và ablation trên cùng protocol

Phiên 12 có 4.532 dòng, ba mẫu WARNING thuộc một lượt thử khí xác nhận. Mọi Isolation Forest dùng cùng 692 dòng nền fit và 157 dòng nền validation đủ kênh. Biến AO, AO temporal, Flame và tương quan nhiệt–AO đều hằng hoặc không xác định trên fit. Mô hình gộp bỏ các biến đó. IF AO độc lập trả UNKNOWN vì không có biến huấn luyện hữu hiệu.

| Phương pháp trên phiên giữ riêng | WARNING được đánh dấu / 3 | ALERT ngoài nhãn WARNING | Coverage | F1 so cùng frame |
|---|---:|---:|---:|---:|
| IF nhiệt/ẩm | 0 | 53 | 99,93% | 0,000 |
| IF nhiệt/ẩm + AO raw | 0 | 53 | 99,91% | 0,000 |
| IF AO temporal | 0 | 0 | 0% | 0,000 |
| IF fusion | 0 | 53 | 99,91% | 0,000 |
| Proxy AO < 2000 | 3 | 0 | 100% | 1,000 |
| Độ giảm AO theo nền causal | 3 | 0 | 99,91% | 1,000 |
| Hybrid tin cậy / đầy đủ | 3 | 53 | 99,93% | 0,102 |

Trên 4.528 dòng đủ điều kiện chung, điểm và trạng thái của IF nhiệt/ẩm, IF + AO, IF fusion khớp hoàn toàn. Khác biệt coverage do mask khi phục vụ. Trong khoảng xác nhận lượt thử khí, detector AO và Hybrid đánh dấu cả ba mẫu thấp. Đối chiếu giả lập bỏ AO, giữ các đầu vào còn lại, Hybrid không đánh dấu mẫu WARNING nào. Trường hợp thay AO bằng 4095 cũng cho 0/3; mất cả nhiệt/ẩm và AO trả 0% coverage. Thay thế này chỉ xảy ra trong dữ liệu stress, không sửa V2.

Ablation cho thấy quy tắc phát hiện độ giảm AO giữ được thông tin trên lượt đã thấy và IF nền chưa học được biến thiên. Kết quả 3/3 cùng frame có tính phụ thuộc với nhãn do firmware tạo và không chứng minh hiệu quả phát hiện ở lượt mới. Không dùng 53 cảnh báo ngoài nhãn để suy ra tỷ lệ báo nhầm thực tế vì thiếu negative exposure đã xác nhận. [Bảng metric](MODEL_BENCHMARK.csv)
