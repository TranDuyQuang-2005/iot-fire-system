> Hồ sơ kế thừa từ checkpoint 599765c. Luồng tự mở phiên, Android 1.3.0 và kết quả mới được ghi trong [báo cáo provisioning](AUTOMATIC_PROVISIONING_REPORT.md) và [ma trận nghiệm thu](WIFI_BLE_ACCEPTANCE_REPORT.md).

# Multi‑WiFi

Lưu tối đa 5 hồ sơ gồm SSID, mật khẩu, priority 0–9 và Unix time lần kết nối thành công khi đồng hồ tin cậy. SSID là định danh để sửa thông tin cùng mạng. Danh sách chỉ trả SSID, priority và metadata kết nối. Mạng thành công gần nhất được thử đầu tiên. Các mạng còn lại xếp theo priority và thời gian thành công.

Kết nối thử đợi sự kiện GOT_IP mới và kiểm đúng SSID. Mỗi lần thử có hạn 15 giây. Khi hết một vòng, backoff tăng từ 5 lên tối đa 60 giây. Mật khẩu mới chỉ được lưu sau kết nối thành công; hồ sơ cũ được giữ khi trial hoặc ghi NVS thất bại. Tùy chọn không ghi nhớ chỉ áp dụng cho kết nối hiện tại. Đổi priority và xóa từng mạng được hỗ trợ từ SoftAP, BLE và API USB cục bộ.

Hotspot 2,4 GHz chuẩn Wi‑Fi được xử lý như một SSID. Các ca roaming, AP đổi kênh trong AP+STA và hotspot thật còn cần kiểm trên bàn.
