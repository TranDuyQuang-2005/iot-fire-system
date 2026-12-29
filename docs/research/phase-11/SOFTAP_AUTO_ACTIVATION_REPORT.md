# Tự kích hoạt SoftAP

Trạng thái **BLOCKED** cho toàn trình tự kích hoạt trên bo production.

Mã af01c21 mở chế độ Automatic khi phiên hiện không mở, Rule cho phép provisioning, STA chưa sẵn sàng, chu kỳ thử mạng đã cạn và đã qua cooldown. Firmware thử các hồ sơ hợp lệ theo ưu tiên. Thời điểm mở phụ thuộc số profile, timeout thử STA và trạng thái bảo vệ. Mốc chính sách hiện có là phiên 300 giây, cooldown 120 giây và tối đa 5 lỗi mã OLED. [Chính sách](../../../firmware/include/provisioning_policy.h) · [Scheduler và cổng SoftAP](../../../firmware/include/wifi_connectivity.h)

| Bước | Bằng chứng |
|---|---|
| Tự mở khi mọi profile không truy cập được | Chưa thử nguyên nhân kích hoạt trên thiết bị |
| SSID Setup, OLED, captive portal, lưu A, MQTT | Kế thừa PASS_REAL Phase 10 cho phiên được mở trong cửa sổ đo |
| Hồ sơ A/B | Ưu tiên 9/4 đã xác nhận, giữ nguyên khi quan sát |
| Khôi phục | So sánh mốc MQTT và mẫu mới sau khi mạng hợp lệ trở lại |

Cửa sổ thử cần AP chỉ thuộc bàn thử, danh sách hồ sơ riêng, Internet dự phòng và người giám sát. Mạng A production thuộc quản trị ngoài phạm vi chủ dự án. Có thể xác minh logic điều kiện qua source trước khi có môi trường vật lý. Firmware production giữ af01c21 trong checkpoint này.
