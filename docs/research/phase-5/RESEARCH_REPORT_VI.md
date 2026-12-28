# Báo cáo nghiên cứu An Tâm Phase 5

## Tóm tắt

Nghiên cứu kiểm định việc bảo toàn dữ liệu IoT, tư vấn theo độ tin cậy cảm biến và kiểm tra firmware trong một pipeline ngoại tuyến. Kết quả chính là phép chuyển nguồn được khóa trước từ TN1947 sang tám lượt FR4019. Cấu hình Hybrid đạt F1 0,500 trên mẫu sạch và F1 0 khi lỗi phối hợp. Hai ca Twin xác minh cutoff và RESET trong harness. Thử nghiệm queue cho thấy ưu tiên mất sự kiện nghiêm trọng và mất tổng có đánh đổi.

## Vấn đề và câu hỏi

Ba hướng nghiên cứu tập trung vào tái lập logic firmware, độ tin cậy của dữ liệu theo đường truyền và khả năng giữ coverage trong khi duy trì Recall và báo nhầm thấp. Kết quả Phase 4 tạo giả thuyết rằng giữ gói đến hạn giúp AI. Phase 5 kiểm tra lại trên nguồn mới và giữ kết quả trái chiều. [Câu hỏi](FINAL_RESEARCH_QUESTIONS.md) · [Related Work](RELATED_WORK_FINAL.md)

## Thiết kế thí nghiệm

Khoá dữ liệu nguồn, tập phân chia, code, trọng số, cost, threshold và phương pháp metric. Dùng G1–G2 fit, G3 calibration và G4 chọn ngưỡng. Đọc tám workbook FR4019 sau khi có manifest. Cohort không gồm bốn workbook Phase 4 đã dùng khảo sát. Nhiệt độ và RH là hai kênh có đơn vị chung. Timestamp chấm theo nguồn, không lùi thời gian để tương đương onset. [Manifest](INDEPENDENT_TEST_MANIFEST.json) · [Ma trận đặc trưng](FEATURE_COMPATIBILITY_MATRIX.csv)

## Kết quả AI và dữ liệu

Đối chứng kiểu V5 dùng kiến trúc tương đương nhưng trọng số fit trong nhiệt–ẩm NIST. Phase 5 trên sạch giảm 2 false positives so với RF và tăng 2 false negatives. Dưới lỗi phối hợp giữ 100% coverage và Recall 0. Hiệu chỉnh cải thiện Brier trong lỗi phối hợp so với V5-style, kết quả sạch kém hơn. Báo AP, PR‑AUC, confusion và khoảng bootstrap tách theo run. Small Scale vẫn BLOCKED cho corrected evaluation, dù cadence counter 10 Hz phù hợp hơn về bậc thời lượng. [Kiểm định](INDEPENDENT_VALIDATION_REPORT.md) · [Đồng hồ](EN54_TIMEBASE_VALIDATION.md)

## Kết quả chịu lỗi và Twin

Với 32 slot, ưu tiên tĩnh giảm số sự kiện nghiêm trọng mất trong outage dài từ 4 còn 0, tổng mất tăng từ 49 lên 55. Reboot ở giữa commit và ACK làm mất 6 ACK đang truyền trong fixture; retry idempotent giữ kết quả độc lập theo ID. Trong mô phỏng FR4019, durable FIFO giữ nhiều gói đến hạn hơn send-once nhưng không làm tăng F1 Hybrid. C++ host chạy 50 frame, cutoff ảo đúng 30.000 ms, xác minh tách ba pha RESET và 200 lần đối chiếu advisory. [Queue](FAULT_TOLERANCE_FINAL_EVALUATION.md) · [Twin](TWIN_SAFETY_INVARIANTS.md) · [Tích hợp](INTEGRATED_EXPERIMENT_REPORT.md)

## Thảo luận và phạm vi kết luận

Nghiên cứu đủ bằng chứng cho một bản thảo pilot về phương pháp, ranh giới điều khiển và chuỗi dữ liệu causal. Kết quả chưa hỗ trợ ưu thế Hybrid chuyển miền, hiệu quả dự báo trước onset hoặc thay F05. Cần cohort đa site có nhãn và mốc onset độc lập, cùng bench an toàn nếu mở rộng tuyên bố sang ESP32 thật. Cả kết quả bất lợi và giới hạn timing được lưu trong báo cáo và bảng gốc. [Giới hạn](RESEARCH_LIMITATIONS.md) · [Tái lập](EXPERIMENT_REPRODUCIBILITY.md)
