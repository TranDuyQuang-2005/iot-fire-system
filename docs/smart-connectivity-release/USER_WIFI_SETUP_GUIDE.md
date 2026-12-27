# Dùng Wi-Fi An Tâm không cần nút

Các bước áp dụng sau khi ESP32 đã được nạp firmware Smart Connectivity tương thích và qua gate. Bo staging đang kết nối qua COM7 chưa chạy bản này. Chọn mạng 2,4 GHz; với hotspot điện thoại, bật chế độ tương thích 2,4 GHz nếu có.

## Khi chưa có Wi-Fi phù hợp

1. Cấp điện cho ESP32. Bo thử mạng đã lưu, tối đa khoảng một phút với đủ năm hồ sơ.
2. Khi OLED báo thiết lập, kết nối điện thoại vào `AnTam-ESP32_001-Setup` bằng mật khẩu SoftAP trên OLED. Giữ kết nối nếu điện thoại cảnh báo mạng chưa có Internet.
3. Mở Captive Portal hoặc gõ `http://192.168.4.1/`. Dùng mã xác thực trên OLED, ghép hai dòng thành một, rồi chọn Wi-Fi và nhập mật khẩu.
4. Chọn **Ghi nhớ mạng** và **Lưu và kết nối**. Nếu nhập sai, sửa lại trong phiên. Thiết bị tự đóng cửa sổ sau khi thành công. Phiên quá 5 phút sẽ đóng; ESP32 thử mạng lại và áp dụng cooldown 2 phút.

## Đổi Wi-Fi qua BLE, kể cả khi không có Internet

1. Mở **An Tâm → Thiết bị → Cài đặt kết nối**. Có thể vào từ màn hình đăng nhập.
2. Bật Bluetooth, cấp quyền cần thiết, quét và chọn đúng ESP32. Chọn **Mở phiên đổi Wi-Fi** để OLED hiển thị mã.
3. Nhập mã OLED, quét hoặc nhập SSID, điền mật khẩu và chọn **Lưu và kết nối**.
4. Xem xác nhận liên kết Wi-Fi. Kiểm MQTT và realtime riêng khi backend đã sẵn sàng. Khi đang cảnh báo hoặc trong thời gian cooldown, phiên mới có thể bị hoãn.

USB Serial của ESP32 chỉ dùng cho kỹ thuật dự phòng và ghi số liệu. Điện thoại không cần kết nối cáp với máy tính.
