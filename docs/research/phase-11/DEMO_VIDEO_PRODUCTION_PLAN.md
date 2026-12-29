# Kế hoạch quay demo

Kế thừa storyboard Phase 10. Trên màn hình dùng chú thích **Thiết bị thật**, **Replay host** hoặc **Mô phỏng** tại thời điểm chuyển cảnh. [Storyboard gốc](../phase-10/VIDEO_STORYBOARD_VI.md)

| Thời lượng | Cảnh và lời thuyết minh |
|---|---|
| 1 phút | 00:00–00:12 ESP32 và OLED. “An Tâm thu tín hiệu cảm biến và giữ luật an toàn tại chỗ.” 00:12–00:32 Web/Android và biểu đồ thật. “Năm chỉ số giữ đúng đơn vị và cho thấy mốc cập nhật.” 00:32–00:45 BLE/OLED bằng màn hình hướng dẫn. “Điện thoại có thể cấu hình offline.” 00:45–01:00 slide ba hướng. “Twin đối chiếu logic, outbox giữ sự kiện trong phạm vi queue, AI có thể trả UNKNOWN.” |
| 3 phút | 00:00–00:35 thiết bị và luồng ESP32 → MQTT → Worker → Web/Android. 00:35–01:15 biểu đồ 24 giờ, khoảng trống và mốc mẫu. 01:15–01:50 BLE/OLED và SoftAP, che mã. 01:50–02:20 replay host state/cutoff. 02:20–02:45 so sánh 27/33 với 33/33 và thời gian đến. 02:45–03:00 F1, UNKNOWN và giới hạn. |
| 5 phút | 00:00–00:50 nhu cầu, kiến trúc và rule tại chỗ. 00:50–01:45 demo live Web/Android, chọn chỉ số, lịch sử, timezone. 01:45–02:35 BLE/OLED, portal và A/B. 02:35–03:20 Twin với trace state, guard, actuator. 03:20–04:00 outbox, ACK sau commit và freshness. 04:00–04:40 Hybrid với matched split, counterexample và UNKNOWN. 04:40–05:00 tổng kết và những phép thử chưa có số đo. |

- **Màn hình.** Ghi mốc thời gian và phiên bản đang chạy. Tắt thông báo riêng tư. Giữ rõ legend, đơn vị ADC và trường dữ liệu thiếu. Kiểm lại màn hình thu để đảm bảo mã, SSID riêng và tài khoản không lộ.
- **ESP32.** Quay mặt bo, màn hình OLED và cảm biến ở trạng thái bình thường. Quay thao tác provisioning với nội dung xác thực che. Dùng overlay hoặc cảnh riêng để minh họa bơm/quạt/còi; theo bàn thử đã xác minh nếu quay thay đổi đầu ra.
- **Dựng hậu kỳ.** Dùng cutaway sơ đồ và footage thật đã có, thêm caption phạm vi bằng chứng. Kịch bản, danh sách cảnh và lời đọc đã chuẩn bị. Chưa có video dựng hoàn chỉnh.
