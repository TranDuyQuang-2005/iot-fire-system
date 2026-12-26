# Đóng góp có bằng chứng và giả thuyết nghiên cứu

| Hướng | Bằng chứng hiện tại | Cần ở Phase 2B |
|---|---|---|
| Fault-tolerant IoT | Journal firmware, ACK sau lưu, watermark DB và command terminal đã qua fixture và loopback. | So ablation có/không từng tầng; xác minh nguồn điện, flash, local tick và thống kê recovery. |
| Firmware-based Twin | C++ host chạy nguồn firmware hiện hành; trace xác định, version hash và 56 observation chuẩn hóa. | So vật lý có mốc chung, lập bảng sai khác, coverage theo V3. |
| Rule + AI | Pipeline có source, clocks, quality, actor-independent labels; thiết kế benchmark và kiến trúc tư vấn. | Nhãn cháy độc lập, holdout thiết bị/sự cố, thử Rule only và AI only cùng nguồn. |

Chưa có kết luận về tính mới quốc tế hoặc cải thiện phát hiện cháy. Phase 2A đóng gói công cụ và dữ liệu đầu vào đã kiểm tra.
