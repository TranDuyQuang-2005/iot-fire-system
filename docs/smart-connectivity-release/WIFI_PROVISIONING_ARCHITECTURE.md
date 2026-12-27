> Hồ sơ kế thừa từ checkpoint 599765c. Luồng tự mở phiên, Android 1.3.0 và kết quả mới được ghi trong [báo cáo provisioning](AUTOMATIC_PROVISIONING_REPORT.md) và [ma trận nghiệm thu](WIFI_BLE_ACCEPTANCE_REPORT.md).

# Kiến trúc thiết lập Wi-Fi

- esp32dev bật SoftAP và Multi‑WiFi trên layout hiện hành. esp32dev-ble-bench chỉ dành cho đo thử trên layout dành cho bo cô lập.
- Khi nhận lệnh vật lý qua USB Serial, firmware kiểm tra quyền local trước khi mở một trong ba chế độ AP, BLE hoặc USB. OLED hiển thị mật khẩu SoftAP và mã phiên ngẫu nhiên. Scan, nhận yêu cầu, kết nối và NVS chạy ngoài vòng điều khiển.
- SoftAP có tối đa một máy trạm. Captive DNS hướng về địa chỉ cục bộ và trang cấu hình được phục vụ ở 192.168.4.1. API cấu hình chỉ nhận trên interface SoftAP và kiểm mã hiện thời. Phiên kéo dài tối đa 300 giây và tự tắt sau kết nối thành công.
- Trên hỏa nguy, nhận input flame hoặc smoke, bơm chạy hoặc fence đang giữ, vòng an toàn thu hồi quyền cấu hình. Vòng network đóng setup và hủy trial chưa commit khi xử lý tiếp. MQTT transport bị ngắt trong trial và tự nối lại qua đường hiện có.
- Pin map và hỗ trợ OLED lấy từ repo. Hồ sơ nhận diện ESP32-D0WD-V3 rev. 3.1, 4 MiB và CP210x. Chưa xác nhận model PCB thương mại hoặc một nút có GPIO dùng được. Vì vậy kích hoạt qua USB hiện là phương thức dự phòng được triển khai; tùy chọn kích hoạt chỉ bằng điện thoại ở địa điểm mới còn mở.

[Tài liệu Arduino ESP32 Wi-Fi API](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/wifi.html)
