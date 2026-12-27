# Công trình liên quan

Kết quả thuộc thiết kế thí nghiệm của tác giả. Các số liệu dưới đây không được gộp vào benchmark An Tâm.

| Công trình | Phương pháp | Dataset | Kết quả | Hạn chế | Khác biệt với An Tâm |
|---|---|---|---|---|---|
| Cleary (2016), NIST TN1947 | Đặc trưng CO và khói để phân biệt fire/nuisance | Các nhóm thử trong phòng, gồm foam và nấu ăn | Báo cáo và phát hành dữ liệu đa cảm biến theo lượt | Điều kiện phòng và sensor chuyên dụng | Benchmark dùng group, so độ bền với lỗi và coverage |
| Mensch, Veley và Cleary (2024), NIST TN2305 | So thế hệ báo khói trong bếp giả lập | Các nguồn aerosol nuisance do nấu ăn | Không thấy cải thiện nuisance nhất quán trên mọi nguồn | Trọng tâm là báo khói và nuisance | Đo báo nhầm theo lượt và ghi mất coverage |
| Solórzano và cộng sự (2022), Sensors and Actuators B | Mảng cảm biến khí và PLS-DA | Fire/nuisance do nhóm tác giả thực hiện, kiểm tra sau trôi | Báo specificity 100%, sensitivity 85% sau bốn tháng ở thiết kế công bố | Cảm biến, khí và bối cảnh khác | Đánh dấu drift chưa kiểm chứng, không quy đổi ADC |
| Deng và cộng sự (2023), Sensors | CNN nhẹ kết hợp nhiều cảm biến | Cháy mô phỏng, non-fire thực và kiểm tra thí nghiệm quy mô nhỏ | Báo accuracy 99,1% trong thiết kế của bài | Positive mô phỏng và miền triển khai khác | Tách tập mô phỏng khỏi ground truth và đánh giá theo run |
| Presti và cộng sự (2025), IEEE INDUSCON | Thiết bị ảo chạy firmware bằng Renode | STM32L4 và ZigBee radio | Trình diễn hoạt động trên bus và radio mô phỏng | Chưa đo timing GPIO của An Tâm | Dùng trực tiếp logic C++ để cô lập parity ở host |
| OASIS MQTT 5.0 (2019) | Đặc tả QoS, session và trạng thái giao nhận | Không áp dụng | Định nghĩa semantics ở tầng MQTT | Không định nghĩa commit DB của ứng dụng | ACK sau commit và dedupe đo ở tầng ứng dụng |
| Akidau và cộng sự (2015), Dataflow | Event time, processing time, watermark và trigger | Mô hình xử lý stream có đến trễ | Mô tả đánh đổi correctness, latency và cost | Semantics tổng quát, khác bộ đếm từng thiết bị | Harness định lượng watermark trên boot/sequence |
| Vergara và cộng sự (2012), Sensors and Actuators B | Ensemble thích nghi với drift cảm biến khí | Dãy MOS theo batch thời gian | Đánh giá phân loại khí khi cảm biến trôi | Nhãn khí không phải cháy | Dùng làm đối chứng nghiên cứu drift, không chẩn đoán MQ-2 |

- [NIST TN1947](https://doi.org/10.6028/NIST.TN.1947) và [dữ liệu NIST](https://doi.org/10.18434/T4530X).
- [NIST TN2305](https://doi.org/10.6028/NIST.TN.2305).
- [Solórzano và cộng sự](https://doi.org/10.1016/j.snb.2021.130961).
- [Deng và cộng sự](https://doi.org/10.3390/s23249689).
- [Presti và cộng sự](https://doi.org/10.1109/INDUSCON66435.2025.11241484).
- [OASIS MQTT 5.0](https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html).
- [Akidau và cộng sự](https://research.google/pubs/the-dataflow-model-a-practical-approach-to-balancing-correctness-latency-and-cost-in-massive-scale-unbounded-out-of-order-data-processing/).
- [Vergara và cộng sự](https://www.sciencedirect.com/science/article/pii/S0925400512002018).

Tổng quan Phase 2A có thêm nghiên cứu occupancy, TinyML và benchmark phát hiện bất thường. [Hồ sơ Phase 2A](../audit/phase-2a/RELATED_WORK_REVIEW.md)
