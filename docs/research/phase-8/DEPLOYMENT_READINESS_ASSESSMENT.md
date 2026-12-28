# Cổng sẵn sàng triển khai

| Điều kiện | FULL_SENSOR | COMMON_SENSOR | AN_TAM_NATIVE |
|---|---|---|---|
| Sensor compatibility | Thiếu CO/CO₂/H₂/PM/VOC/UV ở An Tâm | T/RH có trong backend, cần domain validation | AO/DHT/Flame có thực, DO vắng ở backend |
| Ground truth | Thử nghiệm phòng có nhãn điều kiện | Thừa hưởng nhãn lab, chưa có ground truth target | Một lượt gas, FIRE/negative chưa có chuẩn độc lập |
| Independent validation | BLOCKED | BLOCKED | BLOCKED cho hiệu quả field, kiểm kỹ thuật offline đã chạy |
| Robustness | Có stress test nhận trễ, burst, lỗi clock | Mất nhiệt làm drop mạnh, mất burst cho UNKNOWN | Rail không gắn cờ có thể làm mất toàn bộ đáp ứng gas |
| False alarms / missed | 1/3 nuisance sạch, 4 dương; giữ abstentions | 1/3 nuisance sạch, mất nhiệt chỉ 1/4 có phát hiện | Chỉ rule agreement, không dùng các frame nền làm đối chứng xác nhận |
| Calibration / resource | Chưa chứng minh calibration, đo host | Chưa chứng minh calibration, đo host | Chẩn đoán không xác suất, có profile host |
| Safety separation | Offline | Offline | Offline sidecar, hash host invariants đạt |
| Phân loại | RESEARCH_ONLY | NOT_READY_FOR_DEPLOYMENT | OFFLINE_VALIDATED cho đọc dữ liệu và chẩn đoán phản ứng, supervised fire NOT_READY_FOR_DEPLOYMENT |

Không có mô hình SHADOW_READY. FULL_SENSOR nghiên cứu phụ thuộc kênh. COMMON_SENSOR có thể nhận dữ liệu phần cứng hiện tại về mặt schema, còn thiếu bằng chứng về hiệu quả dự đoán thực địa. AN_TAM_NATIVE phù hợp phân tích hồi cứu và chẩn đoán offline. Không cần nâng cấp phần cứng để tiếp tục nghiên cứu ba nhiệm vụ này. Nhu cầu PM hoặc cảm biến mới chỉ kết luận sau khi mục tiêu dùng thực tế và validation chứng minh lợi ích tăng thêm.
