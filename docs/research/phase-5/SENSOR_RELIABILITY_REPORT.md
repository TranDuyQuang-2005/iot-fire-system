# Sensor reliability

Các ca dữ liệu mới trên cùng tám lượt gồm sạch, mất RH, nhiệt vượt phạm vi, RH hằng và phối hợp mất cụm gói, RH thiếu, timestamp lệch, trễ và duplicate. Tin cậy theo kênh dùng số mẫu, dải giá trị, tuổi mẫu và hằng số kéo dài. Đối chứng RF giữ nguyên khung nhận dữ liệu với imputation feature thiếu cố định.

Phase 5 chấm được 8/8 dưới mất RH, RH hằng hoặc phối hợp, nhưng F1 đều bằng 0. Dưới nhiệt không hợp lệ, mô hình dùng RH nếu còn hợp lệ, chấm 7/8 và F1 0,600. Kết quả cho thấy fallback có thể giữ khả năng chấm trong khi tín hiệu còn lại vẫn thiếu lực phân biệt. Tiếp tục báo cả Recall, miss, UNKNOWN và coverage.

An Tâm Phase 5 không thu thêm mẫu bão hòa. Giữ kết quả 749/749 ADC=4095 và loại MQ‑2 AO khỏi nhóm đầu vào có thể tin của advisory. [Giới hạn MQ‑2](MQ2_RESEARCH_LIMITATIONS.md)
