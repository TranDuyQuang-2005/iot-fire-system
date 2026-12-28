# Advisory từ AN_TAM_REAL_V4

Detector dùng MQ‑2 AO và nền median trong 90 giây, cần tối thiểu ba mẫu trước. Điểm đáp ứng yêu cầu mức ADC ≤2.000 và độ giảm ≥1.000 counts so nền. Tính biên độ, độ dốc, thời gian quan sát thấp, slope nhiệt/ẩm, cờ Flame và mask. Bộ đệm tối đa 96 bản ghi. Xóa lịch sử khi qua phiên, timestamp lùi/trùng hoặc gap receipt trên 35 giây. V4 có giờ backend nhận, nên age ở đây là độ liền receipt, không phải độ trễ từ thời gian sensor lấy mẫu.

| Probe | Số frame WARNING đồng thuận / 3 | MQ‑2 abstain |
|---|---:|---:|
| Snapshot gốc | 3/3 | 35 |
| Bỏ AO | 0/3 | 5.675 |
| Rail cao cố định không có cờ lỗi | 0/3 | 35 |
| Rail được đánh dấu không hợp lệ | 0/3 | 5.675 |

Ba mẫu 158, 153, 159 thuộc một lượt thử khí. Snapshot có 5.672 ADC đúng 4.095 và chín frame cờ Flame. Kết quả đồng thuận WARNING có quan hệ với Rule Engine và không phải recall trên ba ca vật lý độc lập. Rail không gắn cờ lỗi trông giống điều kiện thường thấy; detector không có khả năng xác định stuck hardware chỉ từ một kênh. Cờ Flame là quan sát firmware. Không có nhãn để fit fire detection. [Provenance V4](../phase-6c/AN_TAM_REAL_V4_DATASET_CARD.md)
