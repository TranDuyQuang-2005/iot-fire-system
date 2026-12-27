> Hồ sơ kế thừa từ checkpoint 599765c. Luồng tự mở phiên, Android 1.3.0 và kết quả mới được ghi trong [báo cáo provisioning](AUTOMATIC_PROVISIONING_REPORT.md) và [ma trận nghiệm thu](WIFI_BLE_ACCEPTANCE_REPORT.md).

# BLE provisioning

Discovery sử dụng tên AnTam-ESP32_001 và service UUID 7811ee00-b439-4c95-901b-d03960998206. Firmware dùng ESP‑IDF protocomm Security 1 với PoP ngẫu nhiên 96 bit hiển thị OLED trong phiên vật lý 5 phút. PoP và mật khẩu Wi-Fi không được quảng bá. Bridge Android pin Security 1, kiểm loại và độ dài hai phản hồi handshake rồi truyền thông qua điểm cuối GATT antam. Mã Security 1 và protobuf lấy từ Espressif lib-2.4.4, không dùng ESPDevice hoặc log PoP của lớp đó.

Điểm cuối chỉ hỗ trợ state, scan, đọc từng kết quả hoặc hồ sơ, connect, priority, forget và close. Firmware chấp nhận một phiên GATT; phiên ngắt hoặc hết hạn có thể phải mở lại từ USB. Quá trình đưa input, scan/kết nối và lưu NVS qua network task.

Bản BLE hiện cần layout bench lớn hơn. Chưa có nghiệm thu handshake/MTU, kết nối lại hoặc đồng tồn tại RF trên điện thoại và ESP32 thật. [Espressif Wi-Fi Provisioning](https://docs.espressif.com/projects/esp-idf/en/v4.4.7/esp32/api-reference/provisioning/wifi_provisioning.html)
