# Mức bằng chứng của incident

| Cấp | Áp dụng |
|---|---|
| CONFIRMED_LOG_ACTIVITY | Event/alert phát ra hoặc command ACK/APPLIED đã ghi. Xác nhận phạm vi hoạt động hệ thống. |
| HIGH_CONFIDENCE_INFERENCE | Tín hiệu/chuỗi có đặc trưng phù hợp. Kiểm tra ADC thấp, Flame và trạng thái, uptime giảm & giá trị sau nhỏ, DHT có dấu chất lượng, hoặc tăng nhiệt trên đoạn liền. |
| LOW_CONFIDENCE_INFERENCE | Chỉ có chỉ báo gián tiếp như khoảng trống nhận thiếu log hoặc cờ rule không có đủ chuỗi. |
| USER_CONFIRMED | Kế thừa phạm vi một lượt thử gas của chủ dự án. |
| INDEPENDENT_GROUND_TRUTH | Đòi chuẩn đối chiếu độc lập đã xác minh, hiện 0 trên An Tâm. |
| UNKNOWN | Bằng chứng về hiện tượng còn thiếu. Vẫn có thể có hoạt động hệ thống trong log. |

Trong 33 cụm chưa được xác nhận, 11 kết luận hiện tượng ở cấp CONFIRMED_LOG_ACTIVITY, 19 ở HIGH_CONFIDENCE_INFERENCE và 3 UNKNOWN. Cấp được gán theo quy tắc và độ nhất quán, ở dạng thứ bậc. Phạm vi quan sát và hiện tượng có hai cột evidence riêng. Sáu frame riêng biệt có dấu hiệu uptime khởi đầu lại. Để tránh nhầm counter wrap/arrival gián đoạn, tiêu chí yêu cầu giảm ≥60 giây, giá trị mới ≤120 giây, counter cũ dưới vùng wrap và thứ tự receipt tăng. Uptime giảm bên trong hoặc sát cửa sổ recovery là đặc trưng suy luận, vẫn có thể có mất mẫu hoặc thông tin boot thiếu.

Firmware update cần chứng từ liên kết với thiết bị và thời điểm. Không gán nguyên nhân vật lý, loại khí, ngưỡng nồng độ hoặc giờ onset từ các marker hiện có.
