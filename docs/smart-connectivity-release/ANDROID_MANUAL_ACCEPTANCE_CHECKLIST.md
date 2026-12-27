# Checklist Android 1.3.0

APK com.iotfire.monitoring, versionCode 6, ký bằng chứng thư production. Không dùng ADB, USB Debugging hoặc cài tự động. Tự cài bản cập nhật sau khi bo chạy firmware phù hợp và môi trường tương ứng đã được duyệt.

- [ ] Cài đè giữ dữ liệu, mở màn hình đăng nhập và mục Thiết bị → Cài đặt kết nối.
- [ ] Cho phép Thiết bị ở gần hoặc Location trên Android cũ. Thử tắt Bluetooth rồi bật lại.
- [ ] Khi bo ở NORMAL, quét đúng mã ESP32, chọn **Mở phiên đổi Wi-Fi**, đối chiếu mã trên OLED. Thử mã sai trước khi xác thực mã đúng.
- [ ] Thử Wi-Fi 2,4 GHz và hotspot, mật khẩu sai và đúng, tắt/mở BLE, thoát ứng dụng khi đang cấu hình.
- [ ] Đợi phiên tự đóng; kiểm đúng thiết bị, chỉ báo stale/offline và dữ liệu realtime mới từ backend đã xác thực.
- [ ] Với Firebase staging, kiểm tra quyền và FCM khi app mở, chạy nền và bị đóng. Dùng sự kiện thử đã duyệt.

Tất cả các mục trên chưa thực hiện trên điện thoại trong phiên này.
