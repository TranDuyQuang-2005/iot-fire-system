# Chất lượng AN_TAM_REAL

Quan sát chỉ đọc từ một ESP32 vào 27/12/2026 UTC. Có 580 bản lịch sử và 32 frame WebSocket. Sáu timestamp nhận trùng, hợp theo khóa đó có 606 thời điểm. Hai nguồn được phân tích riêng vì cùng thiết bị và có bản ghi giao nhau.

| Chỉ tiêu | Lịch sử | Realtime |
|---|---:|---:|
| ADC MQ-2 đúng 4095 | 580/580 | 32/32 |
| DO khả dụng | 0 | 0 |
| Source timestamp, boot ID, sequence | 0/580 mỗi trường | 32/32 mỗi trường |
| Cadence median / p95 | 10,044 / 10,647 s | 2,031 / 2,054 s |
| Khoảng cách lớn hơn 3 lần median | 3 | 0 |
| Độ lệch thời điểm nguồn và nhận, p95 tuyệt đối | Không xác định | 1,157 s |
| NORMAL | 580/580 | 32/32 |

Cờ chất lượng bao gồm ADC_ENDPOINT, CONSTANT_SENSOR_WINDOW, NO_MQ2_DO, SENSOR_DRIFT_UNASSESSED, SENSOR_ANOMALY_CANDIDATE và SENSOR_QUALITY_UNVERIFIED. Đọc 4095 liên tục đủ để loại kênh ra khỏi mô hình tư vấn hiện trường, còn nguyên nhân điện và drift cần chuẩn tham chiếu. Cadence giãn là dấu hiệu cần ghi nhận, chưa đủ để phân biệt mất gói với lịch lấy mẫu. Timestamp realtime có độ phân giải giây. Lịch sử ghi nhận một cờ fan on thụ động. Không có nhãn độc lập.

Nhiệt lịch sử từ 29,7 đến 30,7°C, ẩm từ 51,7 đến 55,1%. Hai Isolation Forest có và bỏ ADC lần lượt dùng 12 và 8 biến, train/validation/test 339/106/109 cửa sổ có purge 4 dòng mỗi biên. Cả hai tạo 0 tư vấn trên 109 cửa sổ và có 0 quyết định khác nhau. Đây là so sánh không nhãn trong một đoạn có ADC cố định.
