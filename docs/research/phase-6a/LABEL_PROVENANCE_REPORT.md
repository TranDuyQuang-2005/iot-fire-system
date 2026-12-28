# Nguồn nhãn và giới hạn suy luận

| Nhãn | Cách dùng |
|---|---|
| USER_CONFIRMED_GAS_EXPOSURE | **Một** cụm I123. Chủ dự án xác nhận đã thử khí thật trong khung thời gian được trình bày. Không gán từng mẫu trong khung là tiếp xúc, không đếm hai xung thành hai lượt thử. |
| INDEPENDENT_GROUND_TRUTH | **0** ca có đối chứng độc lập bằng log thiết bị tham chiếu, định lượng exposure hoặc timestamp bắt đầu cháy. |
| FIRMWARE_RULE_LABEL | State, mực khói và cờ quan sát do firmware. Dùng state WARNING làm nhãn đối chiếu ở cấp mẫu, ghi rõ đánh giá cùng thời điểm. |
| EVENT_LOG_LABEL | Events và Alerts từ backend. Có thể cùng nguồn firmware hoặc điều kiện hệ thống. CreatedAt là thời gian backend, OccurredAt là thời điểm nguồn khi có. |
| COMMAND_LOG | Yêu cầu, kết quả và xác nhận RESET/lệnh, không tạo ground truth cấp hiện tượng. |
| UNLABELED | Dữ liệu chưa có xác nhận vật lý. Nhiều mẫu NORMAL không đại diện cho negative exposure đã xác minh. |

Số ca có xác nhận chủ dự án là một. Số ca cháy xác nhận độc lập là 0. Hai event có timestamp OccurredAt tại lượt thử khí là timestamp **sự kiện firmware**, không phải mốc nguồn khí bắt đầu. Pha kiểm định dự báo sớm vẫn BLOCKED.
