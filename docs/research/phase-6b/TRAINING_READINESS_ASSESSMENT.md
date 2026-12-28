# Mức sẵn sàng cho học máy Phase 6B

| Điều kiện | AN_TAM_REAL_V3 | UCI 309 |
|---|---|---|
| Đơn vị và phân bổ | 34 cụm có telemetry, 6 block dùng chung mẫu, một lượt gas do chủ dự án xác nhận | 180 lượt trong 30 cấu hình hỗn hợp, 18/6/6 cấu hình train/validation/test |
| Hai lớp độc lập | 0 lượt dương và 0 lượt âm có ground truth độc lập cho endpoint cháy, 0 lượt âm exposure xác minh | Hai cửa sổ theo pha trước và trong can thiệp của mỗi lượt, ghép cặp |
| Cảm biến | MQ-2 ADC bão hòa phần lớn snapshot, ba mẫu ở ngoài mức trần, Flame dạng cờ | 8 kênh TGS MOX, khác loại cảm biến và thang đo |
| Thời gian | Giữ thời gian nhận và thời gian thiết bị/sự kiện nếu có, thiếu onset độc lập | Pha bơm khí theo protocol, chưa biết thời điểm khí tới cảm biến |
| Kết luận | Khảo sát phản ứng và rule agreement. 0 lượt đủ điều kiện cho train và 0 lượt cho test xác định hiệu quả trên thiết bị | Đủ cho benchmark phân biệt pha bơm khí nội miền trên các nồng độ giữ riêng |

AN_TAM_REAL_V3 giữ một lượt gas I123. Hai nhịp ADC không tạo thêm lượt. Chưa xác nhận ca khói, Flame, nhiệt độ, điều khiển thủ công hoặc cháy thực tế nào từ 33 cụm đang chờ. Có thể ưu tiên rà các cụm có nguồn đối chiếu và phân nhóm cùng phiên. Nếu đủ dương/âm, giữ riêng các phiên theo ngày, thiết bị hoặc nơi thử, rồi khóa protocol trước khi xem tập test.

## Kết quả UCI 309

Chốt 108/36/36 lượt trước khi mở mẫu test. Hai lượt train thiếu cặp cửa sổ hợp lệ nên 106 lượt được dùng để fit. Test có đủ 36 lượt và 72 cửa sổ. Cửa sổ trước bơm khí 35–55 s, cửa sổ đang bơm khí 95–115 s. Đặc trưng dựa trên đoạn nền đầu lượt và giá trị TGS MOX. Holdout gồm sáu cấu hình hỗn hợp, ngưỡng được chọn ở validation. Tính F1 theo cửa sổ, bootstrap theo cấu hình và giữ cửa sổ ghép cặp.

| Phương pháp | F1 đủ 8 kênh | F1 thiếu 3 kênh | Coverage thiếu 3 kênh | Precision / Recall đủ kênh |
|---|---:|---:|---:|---:|
| Proxy biên độ native | 0,839 | 0,825 | 100% | 1,000 / 0,722 |
| Random Forest snapshot | 0,892 | — | 0% | 1,000 / 0,806 |
| Random Forest temporal | 0,892 | — | 0% | 1,000 / 0,806 |
| Hybrid xét độ tin cậy kênh | 0,866 | 0,866 | 100% | 0,935 / 0,806 |

Hybrid thêm hai false positive trên 36 cửa sổ trước bơm khí ở test đủ kênh. Khoảng bootstrap 95% cho F1 Hybrid trừ RF temporal là −0,053 đến 0,000 qua sáu cấu hình holdout. Khi mất toàn bộ MOX, cả bốn phương pháp trả UNKNOWN, coverage 0%. CSV giữ số UNKNOWN và số lượt, F1 0 khi không có quyết định dương theo quy ước tính đầy đủ cohort. Các hàng coverage 0% không được diễn giải như dự đoán âm. Các cửa sổ nền cùng lượt là đối chứng theo thiết kế. Giới hạn gồm một wind tunnel, khoảng thời gian thí nghiệm cố định, thiếu nền hiện trường và thiếu nhiễu ngoài các hỗn hợp lưu hồ sơ. Kết quả chỉ đánh giá protocol UCI, chưa xác lập hiệu quả trên An Tâm hoặc cảnh báo sớm cháy.

Xem [bảng metric](MODEL_BENCHMARK_UPDATE.csv), [protocol đã khóa](UCI309_LOCK.json) và [nguồn UCI](https://doi.org/10.24432/C5JS5P).
