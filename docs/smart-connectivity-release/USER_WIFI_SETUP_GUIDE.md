# Hướng dẫn Wi-Fi An Tâm

Các bước dưới đây dùng sau khi bo được nạp firmware phù hợp và qua nghiệm thu. Bo đang chạy firmware cũ chưa có các lệnh thiết lập này. Cho hotspot hoặc router phát băng 2,4 GHz.

## SoftAP

1. Cắm ESP32 vào máy tính bằng USB. Mở Serial Monitor ở 115200 baud với LF hoặc CRLF. Khi bo ở NORMAL và OLED hoạt động, gửi `WIFI AP`.
2. Trên điện thoại, chọn mạng `AnTam-ESP32_001-Setup`. Nhập mật khẩu SoftAP hiển thị trên OLED. Giữ kết nối nếu điện thoại báo mạng không có Internet.
3. Mở trang tự hiện hoặc vào `http://192.168.4.1/`. Nhập mã OLED gồm hai dòng nối liền nhau. Chọn quét Wi-Fi, chọn SSID 2,4 GHz hoặc nhập tên thủ công.
4. Nhập mật khẩu mạng, chọn **Ghi nhớ mạng** nếu muốn tự kết nối lại và nhấn **Lưu và kết nối**. Nếu sai mật khẩu, thử lại trên phiên còn hạn. Nếu chuyển điểm với một SSID đã lưu, ESP32 tự thử kết nối lại. Khi dùng hotspot, bật chế độ tương thích 2,4 GHz nếu có.
5. Trang cho phép đổi priority và quên từng mạng. Sau khi xác nhận Wi-Fi thành công, thiết bị đóng SoftAP. Kiểm MQTT và dữ liệu mới trên dashboard khi có Internet.

## Bluetooth

1. Dùng bo bàn thử đã nạp đúng bản BLE và layout được chấp thuận. Gửi `WIFI BLE` qua USB khi bo ở NORMAL.
2. Trong An Tâm 1.2.0, chọn **Thiết bị → Cài đặt kết nối**, hoặc mở mục đó ở màn hình đăng nhập. Bật Bluetooth và cấp quyền Thiết bị ở gần nếu máy hỏi.
3. Chọn **Quét ESP32 gần đó**, chọn đúng `AnTam-ESP32_001`, nhập mã OLED và chọn **Xác thực và kết nối**. Quét Wi-Fi, chọn mạng, nhập mật khẩu và lưu.
4. Nếu Bluetooth gián đoạn hoặc phiên hết hạn, mở lại chế độ cấu hình rồi quét lại. Dùng SoftAP nếu bo đang dùng layout production hiện tại.

USB ở hai cách trên là cáp ESP32 với máy tính để kích hoạt một phiên. Android không cần USB hoặc ADB. Chế độ kích hoạt không cần máy tính chưa được phát hành vì chưa xác minh chân nút an toàn.

## USB dự phòng

Chạy `tools/hardware-acceptance/Set-DeviceWifi.ps1 -PortName COM7 -Ssid "TenMang"` từ worktree. Nhập mật khẩu vào prompt ẩn. Dùng `-Temporary` nếu chỉ muốn kết nối phiên hiện tại.
