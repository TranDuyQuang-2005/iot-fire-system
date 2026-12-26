# Feature engineering theo từng task

Forecast chỉ dùng dữ liệu có trước decision time: lag nhiệt/ẩm, slope theo actual intervals, gas ADC và độ biến thiên, flame raw/confirm lịch sử nếu phân tích cho phép, quality và age. Không dùng FIRE tương lai, ACK, sự kiện hậu nghiệm hay outcome actuator làm feature báo sớm. Xác định horizon sau khi biết cadence và mốc onset độc lập.

Anomaly xem độ lệch rolling robust median/MAD và rate-of-change. Fault xem chuỗi hằng, tuổi mẫu, tỷ lệ mất gói, drift và inconsistency giữa cảm biến. Zero là giá trị hợp lệ khi sensor contract cho phép. Hợp nhất khung thời gian chỉ trong train; ghi cutoffs và đo tác động thiếu dữ liệu theo nguồn. Không đổi CO₂ ppm hoặc MOS resistance thành MQ-2 ADC.
