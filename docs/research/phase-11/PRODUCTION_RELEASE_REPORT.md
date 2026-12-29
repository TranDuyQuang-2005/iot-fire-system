# Phạm vi phát hành Phase 11

| Thành phần | Cũ | Phase 11 | Trạng thái |
|---|---|---|---|
| Android | 1.3.1 / 7 | 1.3.2 / 8, com.iotfire.monitoring | BUILD_PASS, chứng thư production và cài ADB đã xác minh |
| Firebase Hosting | main-Q4UV3CQ7.js | main-Q4UV3CQ7.js | Bản live giữ từ Phase 10. HTTP 200 và SHA-256 đã đối chiếu |
| Cloudflare Worker | Phase 10 | Phase 10 | Health HTTP 200, không có bản Worker mới |
| ESP32 | af01c21 | af01c21 | Kế thừa readback COM7, không nạp Phase 11 |
| Supabase | Schema Phase 10 | Schema Phase 10 | Đọc record và sự kiện. Không migration |
| I07/FCM | PASS_OWNER_CONFIRMED | PASS_OWNER_CONFIRMED | Kế thừa |

Android APK có 6.014.677 byte. Gói ký production có SHA-256 `d7390e473978d0e4e11ac36ec37218272a2e099b72938161947534aeb22c07e9`. Chứng thư APK SHA-256 `0d01df619b74ecaced65f1ac45a5ccba95c971ae9fbce6c152690e82e4b7c646` khớp 1.3.1. Commit nguồn `9a36960d307f93e4568c2235734564765633366e`. Web asset live SHA-256 `4bf17790c799e5a07e69f5e2e09ba91c61c49b8d8146f60e94486e1a077a69eb`.

Đã chạy Angular production build, TypeScript noEmit, hồi quy inset và chart có mục tiêu, đồng bộ Android, Gradle assembleRelease và apksigner verify. Đã dùng ADB install -r và kiểm tra versionName/versionCode bên thiết bị. APK phát hành trực tiếp qua tệp. Firebase, Worker và Supabase không cần triển khai vì diff ứng dụng chỉ có hiệu lực trên Android.

## Khôi phục

Giữ APK 1.3.1 và SHA đã bàn giao Phase 10. Khi cần khôi phục mà vẫn giữ dữ liệu ứng dụng, tạo bản sửa tiến từ commit trước thay đổi Android, dùng versionCode cao hơn 8 và cùng chứng thư production. Hồi quy nhanh trạng thái đăng nhập, Biểu đồ và Cài đặt kết nối trước khi cài. Android chặn downgrade thông thường; không gỡ cài đặt để hạ phiên bản trong cửa sổ này. Manifests Phase 10 giữ các chỉ dẫn riêng cho Hosting, Worker và firmware.
