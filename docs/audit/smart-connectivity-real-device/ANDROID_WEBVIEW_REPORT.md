# Android production và Native WebView

ADB xác định một điện thoại thật qua USB, model `2510DRA23E`, Android 15 (API 35). Package cài là `com.iotfire.monitoring`, versionName `1.3.0`, versionCode `6`. SHA‑256 của APK cài trùng artifact đã phát hành, chứng thư khớp manifest và `apksigner verify` thành công.

`BLUETOOTH_SCAN`, `BLUETOOTH_CONNECT` và `POST_NOTIFICATIONS` đều được cấp. WebView là `com.google.android.webview` phiên bản `159.0.8154.107`. MainActivity khởi động thành công và Dashboard đã mở trong Android WebView.

Qua giao diện WebView, An Tâm gọi plugin Capacitor để quét đúng ESP32_001, mở phiên GATT, xác thực bằng mã OLED nhập trên điện thoại và gửi yêu cầu Wi-Fi. Kết quả xác thực và trạng thái thay mạng đối chiếu với [báo cáo BLE](BLE_ACCEPTANCE_REPORT.md) và [Multi‑WiFi](MULTI_WIFI_ACCEPTANCE_REPORT.md).

Sau lượt thử Android offline, Wi-Fi và dữ liệu di động đều được trả về trạng thái bật. Chủ thiết bị đăng nhập lại trên điện thoại. Dashboard sau đó hiển thị Đã kết nối ở ba quan sát liên tiếp.

APK giữ nguyên. Bản trích APK dùng để tính chữ ký, cây UI thô và log Android thô nằm ngoài gói bàn giao.
