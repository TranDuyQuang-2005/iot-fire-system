# Nghiệm thu Android và bàn thử

## BLE trên thiết bị đang vận hành

1. Khi hệ thống ở NORMAL, mở **An Tâm → Thiết bị → Cài đặt kết nối**, bật Bluetooth và cấp quyền Thiết bị ở gần. Có thể vào từ màn hình đăng nhập khi điện thoại không có Internet.
2. Bấm **Quét**, chọn đúng ESP32 và ghi thời gian từ lúc bấm đến lúc thấy thiết bị. Chọn **Mở phiên đổi Wi‑Fi**. Ghép hai dòng mã trên OLED và nhập vào An Tâm. Ghi thời gian từ lúc gửi mã đến kết quả.
3. Bấm **Ngắt kết nối** hoặc **Kết thúc phiên** khi có nút này. Giữ nguyên Wi‑Fi và các hồ sơ đang dùng. Chỉ ghi kết quả và thời gian đo; giữ mã OLED, SSID và mật khẩu trong thiết bị.

## Các ca đổi mạng trên bàn thử staging

1. Dùng ESP32 thử với APK 1.3.0, broker staging, hai AP 2,4 GHz thử và tải đã cách ly. Ghi build, giờ UTC, SSID bí danh và AP đang kết nối. Giữ thiết bị production vận hành độc lập.
2. Mở BLE như trên, nhập mạng B và lưu. Đo từ lúc bấm **Lưu và kết nối** đến khi có IP, đến MQTT CONNECT mới và đến frame realtime đầu. Quan sát phiên BLE tự đóng. Lặp tối thiểu ba lần cho mỗi kịch bản để báo số đạt trên tổng số lượt.
3. Thử một mật khẩu mạng B sai trên bàn thử. Sau khi kết quả báo lỗi, xác minh mạng A vẫn nằm trong hồ sơ và bo quay lại mạng phù hợp. Ghi thời gian gián đoạn và tỷ lệ phục hồi.
4. Lưu lần lượt năm hồ sơ thử. Xác nhận thao tác thêm hồ sơ thứ sáu bị chặn đúng chính sách nếu chưa xóa hồ sơ. Tắt AP ưu tiên của bàn thử, đo thời gian chuyển sang AP dự phòng và xác nhận MQTT/telemetry trở lại.
5. Làm các AP thử không khả dụng, đợi ESP32 tự mở SoftAP. Trên Android giữ kết nối với SoftAP nếu hiện cảnh báo thiếu Internet. Mở Captive Portal hoặc trang địa chỉ cục bộ từ [hướng dẫn provisioning](../../smart-connectivity-release/USER_WIFI_SETUP_GUIDE.md). Xác minh mã OLED, thử kết nối và ghi thời điểm phiên tự đóng sau khi đạt hoặc hết hạn.
6. Cùng các ca mạng, ghi số lần reboot/watchdog, trạng thái NVS trước/sau và nếu có thể số liệu free entries, latency write/erase và jitter local. Khi chưa có phép đo vật lý, giữ rõ điều kiện đo là BLOCKED.

## FCM staging

Dùng token Android đăng ký vào môi trường staging và sự kiện fixture đã duyệt. Quan sát lần lượt ứng dụng đang mở, về nền và đã đóng. Ghi có thông báo, nội dung, mã sự kiện, thời gian nhận, deep-link, hành vi chống lặp và kết quả mở màn hình. Ca này chờ cơ sở FCM staging riêng. Dữ liệu thông báo production giữ nguyên.

Mẫu ghi mỗi lượt gồm ID ca, build, môi trường, phút bắt đầu UTC, số lần thử, số lần đạt, thời gian discovery/OLED/IP/MQTT/frame đầu, kết quả, phiên đã đóng hay chưa và lý do BLOCKED nếu có.
