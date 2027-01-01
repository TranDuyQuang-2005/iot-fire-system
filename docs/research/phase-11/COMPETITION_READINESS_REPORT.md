# Hồ sơ dự thi và bảo vệ An Tâm

**Tên đề tài đề xuất.** An Tâm – giám sát nguy cơ cháy tại biên với kiểm chứng firmware, giao nhận chịu lỗi và tư vấn có nhận thức chất lượng dữ liệu.

**Tóm tắt.** ESP32 xử lý cảm biến và điều khiển tại chỗ theo Rule V3. MQTT/TLS chuyển dữ liệu đến Worker và Supabase cho Web/Android. Cụm nghiên cứu gồm Digital Twin dùng logic firmware, giao sự kiện có ACK/idempotency và Hybrid có UNKNOWN. Phương án giải quyết mất Internet tách xử lý tại chỗ, giao nhận bền có giới hạn và độ tươi dữ liệu hiển thị.

| Thành phần hồ sơ | Nội dung dùng khi nộp |
|---|---|
| Bài toán và nhu cầu | Bất ổn mạng, cảm biến dị biệt, cảnh báo nhiễu và nguy cơ dùng tín hiệu cũ trong giám sát |
| Giải pháp, kiến trúc, công nghệ | ESP32, DHT22, MQ‑2 ADC, Flame, Rule V3, BLE/OLED, SoftAP, MQTT/TLS, Worker, Supabase, Firebase, Angular/Capacitor |
| Dataset | Giữ theo run/site, phân biệt public, native, có nhãn độc lập, weak label và fixture |
| Ba nghiên cứu và điểm mới | Digital Twin dùng logic thật, giao nhận chịu lỗi đánh giá cùng freshness/AI, Hybrid abstention tách actuator |
| Thực nghiệm | 73/73 frame host, cutoff host 30.000 ms, 27/33 → 33/33 unique trong fixture, F1 0,889 trên bảy lượt đã mở và 7 UNKNOWN khi mất gói dài |
| Khả thi và mở rộng | Prototype đang chạy, cấu hình mạng không cần Internet điện thoại qua BLE. Các ca nhiều thiết bị ở mô phỏng; còn đánh giá tải production, quota và vận hành |
| Giới hạn và bước tiếp | Kiểm định fire/nuisance độc lập, timing phần cứng và đo recovery còn thiếu. Cửa sổ production 48 giờ đã truy vấn, nhưng thiếu 47 giờ 16 phút bản ghi ở đuôi. |
| Demo | Bản chạy thật, biểu đồ thật, minh họa tình huống nguy hiểm bằng replay có ghi nhãn |
| Mã nguồn | [GitHub An Tâm](https://github.com/TranDuyQuang-2005/iot-fire-system) |

Hồ sơ tổng quát dùng cho dự thi nghiên cứu khoa học hoặc đổi mới sáng tạo. Chưa có tên cuộc thi hoặc thể lệ để đối chiếu yêu cầu nộp. Phần cập nhật sản phẩm và giới hạn chỉ bổ sung vào tài liệu Phase 10. [Kế hoạch quay](DEMO_VIDEO_PRODUCTION_PLAN.md) · [Phản biện](DEFENSE_QA_FINAL.md)
