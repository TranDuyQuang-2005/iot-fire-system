# Cảm biến và ngõ ra của An Tâm

| Thành phần | Pin và bằng chứng | Vai trò trong nghiên cứu |
|---|---|---|
| ESP32 | Target esp32dev, hồ sơ một bộ thiết bị. Uptime và telemetry có trong snapshot. | Mã bo/phiên bản vật lý không được kiểm lại trong phase offline. |
| DHT22 | GPIO18, có Temperature, Humidity, TemperatureRate, DhtOk và DhtQuality trong hợp đồng telemetry. | Mô hình T/RH dùng đơn vị °C, % RH và cổng kiểm tra quality. |
| MQ-2 AO | GPIO34, firmware đọc analog, gửi smokeRaw. | ADC 0–4095 theo máy, phản ứng giảm đã thấy. |
| MQ-2 DO | GPIO35, firmware gọi digitalRead và in Serial. | collectTelemetry và nguồn V4 không có trường DO. Không dùng cho mô hình backend. |
| Flame | GPIO23, active-low trong firmware, gửi flameDetected và flameConfirmed. | Sử dụng cờ đã báo; không ánh xạ photon UV. |
| OLED | GPIO32 SDA, GPIO33 SCL, địa chỉ 0x3C. | Hiển thị, không có feature đầu vào. |
| Relay, bơm, quạt | Hai ngõ GPIO21 bơm và GPIO25 quạt, HIGH = ON theo pin map. | Trạng thái báo cáo dùng đối chiếu, không phải feature và không kích hoạt tải. |
| Còi | GPIO19, active-high theo cấu hình. | Ngõ ra safety, không tạo lệnh. |

Snapshot V4 kế thừa 5.675 frame, median receipt 10,051 giây dù firmware có nhịp tạo telemetry cấu hình 2 giây. Có 9 frame FlameDetected=true, 5.142 frame có DhtQuality OK, 533 frame thiếu trường quality lịch sử. Đầu vào phải phân biệt thời gian nhận với thời gian lấy mẫu. V4 không có clock lấy mẫu độc lập đủ cho đo freshness mạng. Cờ firmware kiểm tra nội bộ DHT vẫn được sử dụng khi có.

Xem [pin map](../../../firmware/include/config.h), [telemetry](../../../firmware/src/main.cpp), [hồ sơ thiết bị](../../audit/phase-1b/HARDWARE_INVENTORY.md) và [Rule V3](../../audit/phase-0c/RULE_BASELINE_V3.json).
