# Nghiệm thu lại quét Wi‑Fi và FCM

Kiểm tra ngày 27/12/2026 trên Android thật (API 35) và ESP32_001 production. Mốc nguồn `2bf739c`, sửa active scan `0f231a2`. Giữ báo cáo đợt trước để đối chiếu.

## Firmware và Wi‑Fi Scan

- Chủ thiết bị báo đã tự nạp firmware có sửa 120 ms/kênh. Main chứa sửa đổi ở cả PlatformIO lẫn Arduino. Image PlatformIO trong thư mục làm việc có SHA‑256 `14842f45e04026dbd8d1fb892ac6a130683ca783fb3e0872b9a69d7e7ec8cf2d`. ELF build cục bộ truyền 120 ms vào SDK tại câu lệnh gọi quét. Ứng viên bảo vệ bằng DPAPI có SHA‑256 `237baede2b8ec60b97b18eab45a7fa768fab79f056bcba79e74abd45ce0345a8`, cũng truyền 120 ms. Hai binary khác hash. Chưa có log verify của lần nạp hoặc dấu phiên bản trong telemetry để đối chiếu binary đang chạy.
- ESP32 kết nối production EMQX qua đường cấu hình MQTT TLS 8883. COM7 chỉ được nhận dạng qua Windows. Trong 180 giây quan sát, WebSocket nhận 90 frame liên tiếp epoch 64, sequence 54–143. Các cờ bơm, quạt, còi đều OFF. Epoch cao hơn mốc trước đó, phù hợp với việc đã khởi động lại. Không thấy đổi epoch trong cửa sổ. Chưa có log watchdog trực tiếp.
- Sau khi nhập mã OLED, Android đọc được ba hồ sơ, cùng số lượng đã quan sát ở đợt trước. Không sửa, xóa hoặc ghi lại cấu hình. Không xác nhận được byte-level NVS qua phép đọc hồ sơ này.
- Lượt quét online đầu tiên trả lỗi sau 5,625 giây tính đến lúc ADB nhìn thấy. Ba lượt liên tiếp trong phiên sau cũng trả lỗi sau 5,828, 5,140 và 5,296 giây. Tổng **0/4** lượt hiện danh sách SSID. Cả hai phiên đều đóng thành công. Giao diện dùng chung `failed` cho nhiều ca. Khi đã xác thực GATT và scan báo `failed`, source cho thấy hai nhánh cần phân biệt là SDK từ chối khởi tạo hoặc scan kết thúc với mã âm. Chưa có mã lỗi driver để xác định nhánh. Không tăng thời gian quét hoặc dựng bản vá tiếp theo khi chưa có bằng chứng phân biệt.

## FCM

Manifest của APK 1.3.0 khớp package và Firebase project. App ID Firebase biên dịch khớp file cấu hình bên ngoài Git. Google Play Services đã bật, dịch vụ GCM đang có trên máy. App có Capacitor MessagingService và Firebase MessagingService. POST_NOTIFICATIONS được cấp, channel `system` vẫn importance 3, `warning` là 4, `fire_critical` là 5. Power Saver tắt, standby bucket 10, kiểm tra AppOps chưa hiện giới hạn ghi riêng. Chưa xác minh có bật Notification History.

Đã đối chiếu token active duy nhất theo thiết bị và cập nhật thời điểm đăng ký sau khi chủ động mở lại app trước từng lượt. Kiểm thử gửi message `notification` + `data` với nội dung TEST, một token, channel `system`. Hai lượt dùng `proxy: DENY` để quan sát pipeline Android của app.

| Trạng thái đã xác minh | Số lần gửi | HTTP v1 | Độ trễ phản hồi | Bằng chứng điện thoại |
| --- | ---: | --- | ---: | --- |
| Foreground | 1 | 200 | 377 ms | Chưa thấy đúng tiêu đề TEST hoặc thông báo chứa tag tương ứng. |
| Background | 1 | 200 | 281 ms | Chưa thấy Android NotificationRecord chứa cả package và tag. |

Chưa đo được độ trễ giao đến điện thoại. Logcat lấy mẫu không có marker nhận của plugin hoặc lỗi trực tiếp Firebase đủ để quy trách nhiệm. HTTP 200 xác nhận FCM chấp nhận request. Ứng dụng đang hoạt động, cấu hình Firebase khớp và quyền đã cấp. Chưa phân định FCM/GMS nhận message, Android phân phối đến app hay UI không hiện. Ca khóa màn hình, vuốt đóng, Force Stop, khôi phục Internet, deep-link, rung/âm thanh và chống lặp vẫn mở vì chưa có ca dương tính nhận ở thiết bị để làm đối chứng. Không đổi cấu hình Android lâu dài, Firebase, APK hoặc backend. [Firebase nhận message Android](https://firebase.google.com/docs/cloud-messaging/android/receive-messages) · [FCM HTTP v1](https://firebase.google.com/docs/cloud-messaging/send/v1-api)

## SoftAP và Multi‑WiFi

Hồ sơ A và B được giữ. Không có điều kiện xác minh cách vô hiệu hóa độc lập cả ba AP đã lưu và khôi phục mà vẫn giữ an toàn production. Không yêu cầu bo thứ hai. Các ca SoftAP, mật khẩu sai, lưu đủ năm, sửa hoặc xóa hồ sơ đều chưa chạy ở cửa sổ này. Phép thử offline chỉ tác động mạng điện thoại.

Android không có default network và Bluetooth vẫn bật. Discovery thấy đúng ESP32 sau 7,344 giây. GATT mở lời nhắc OLED sau thêm 4,875 giây. Trình tự này không tái hiện lỗi GATT ở lần trước. Chưa quan sát cấu hình đã xác thực khi điện thoại vẫn offline trước deadline. Wi‑Fi và dữ liệu di động đã trở về trạng thái ban đầu.

## Xác minh sau thử

Android đã về trang Thiết bị và hiện Đã kết nối. Web production hiện cùng badge, nhận ba frame thực sequence 245–247. SHA‑256 asset chính trên Hosting trùng bản đã phát hành. REST có xác thực trả 200, WebSocket bắt tay 101 và phản hồi pong. Supabase có ba bản ghi mới cách nhau khoảng 10 giây, mẫu cuối lúc 17:04:15,860 UTC. Hai bộ log Android lấy mẫu không có bản ghi crash/ANR của app.

## Bảo toàn và tiêu chí đóng lỗi

Rule V3, ngưỡng 32/30 °C, cutoff 30 giây và APK giữ nguyên. Không reset/nạp ESP32, không deploy, không tạo alert hệ thống hay điều khiển tải. Để đóng lỗi scan, ưu tiên log verify bản người dùng đã nạp và dữ liệu chẩn đoán đặc hiệu quá trình quét lấy mà không reset. Không xử lý firmware hoặc Android dựa trên một kết quả lỗi UI thiếu định danh runtime.
