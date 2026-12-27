> Hồ sơ kế thừa từ checkpoint 599765c. Luồng tự mở phiên, Android 1.3.0 và kết quả mới được ghi trong [báo cáo provisioning](AUTOMATIC_PROVISIONING_REPORT.md) và [ma trận nghiệm thu](WIFI_BLE_ACCEPTANCE_REPORT.md).

# Android BLE và Web

Cài đặt kết nối có thể mở từ màn hình đăng nhập và mục Thiết bị. Trang mới dùng Appearance cho tiếng Việt/Anh và Light/Dark/System. Web cung cấp hướng dẫn SoftAP và USB. Android thêm plugin AnTamConnectivity, quyền Nearby trên API 31+, quyền vị trí giới hạn API 30 trở xuống, lọc service khi scan và hỗ trợ chọn từ nhiều kết quả. Plugin đóng Bluetooth khi app chạy nền hoặc Activity bị hủy.

OTP trên OLED và mật khẩu Wi‑Fi nằm trong bộ nhớ phiên. Bridge kiểm dịch vụ/MTU và tự kết thúc khi hết thời gian. Trạng thái nhận từ ESP32 có hạn 12 giây. Wi‑Fi liên kết, MQTT và telemetry realtime được báo riêng. Phiên hiện tại chưa đo được khả năng truy cập Internet độc lập khi Wi‑Fi online và MQTT offline.

[Android Bluetooth permissions](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions) · [Capacitor Android plugin](https://capacitorjs.com/docs/v8/plugins/android)
