# Chẩn đoán thụ động MQ‑2

- Firmware đọc AO trên GPIO34 và DO trên GPIO35. AO được lấy trung bình 10 mẫu, với ADC 12 bit và mức suy hao `ADC_11db`. Giá trị publish `smokeRaw` đi từ biến trung bình AO và được ghi vào `SensorReadings.SmokeRaw`. DO có trong dòng Serial nhưng không có trong payload telemetry hiện hành.
- Snapshot production chỉ đọc ngày 27/12/2026 lấy 360 dòng gần nhất của `ESP32_001`, từ 09/12 16:50:13 UTC đến 27/12 16:12:03 UTC. Cả 360 dòng có AO bằng 4095, không có AO rỗng hoặc ID dòng trùng. Đây là khoảng bao phủ của các dòng trả về.
- Rule V3 diễn giải AO cao ở vùng bình thường và AO thấp qua các ngưỡng khí/khói. Mức 4095 là mã cực đại, nên bộ dữ liệu này không phân giải được biến thiên khí ở đầu thang. Ai sử dụng tập nghiên cứu cần gắn cờ bão hòa/đầu thang, giữ nguyên provenance, và tránh dùng các giá trị này làm nhãn cháy hoặc làm đặc trưng có độ phân giải đã xác nhận.
- Các giả thuyết còn phù hợp với dữ liệu gồm điện áp AO chạm biên ADC ở điều kiện bình thường, cấu hình đầu ra module hoặc chia áp, và tín hiệu đường AO bị giữ cao. Thiếu số đo AO ở chân thực và giá trị DO đồng thời để phân biệt. ESP32 dùng mã ADC thô. [Tài liệu ADC của Espressif](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/adc.html)

Chỉ quan sát production và đối chiếu mã nguồn. COM7 được nhận dạng thụ động, không được mở. Giá trị DO hiện tại, hiệu chuẩn điện áp và đáp ứng với thay đổi môi trường chưa được đo. Giữ nguyên firmware, ngưỡng và dây nối.
