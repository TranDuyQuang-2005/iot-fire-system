# Kiểm tra lại nghiệm thu An Tâm ngày 29/12/2026

Đợt kiểm tra này kế thừa checkpoint nghiên cứu Phase 8 và hồ sơ nghiệm thu ban đầu của Phase 9 tại commit 87cc7b31c8db0583e2af66c2a25b6965645e0ffe.

| Phạm vi | Quan sát | Đánh giá |
|---|---|---|
| Android USB | Android 15/API 35, An Tâm 1.3.0/6. SHA-256 base APK khớp hồ sơ phát hành. Quyền Bluetooth scan/connect và thông báo đã cấp. Dashboard báo Mất kết nối. | PASS_REAL cho nhận dạng APK, quyền và quan sát UI |
| ESP32 USB | Silicon Labs USB-UART được nhận diện trên COM7. Cổng Serial giữ đóng. | PASS_REAL cho nhận diện USB |
| Worker và Hosting | Health và Web trả 200. REST và realtime khi thiếu auth trả 401. Hash asset Hosting khớp hồ sơ. Không có kết quả deployment ID từ cấu hình quản lý cục bộ. | PASS_PRODUCTION cho HTTPS và auth gate, PARTIAL cho deployment |
| ESP32 và dữ liệu production | Hai lần đọc trong khoảng 16:34:30–16:34:51 UTC cho thấy không có MQTT session khớp. Hàng cuối Supabase lúc 16:39:17 UTC ngày 28/12, gần 24 giờ cũ. Có event DEVICE_OFFLINE lúc 16:39:39 UTC ngày 28/12. Lần kiểm lại lúc 16:42 UTC cho kết quả tương tự. | FAIL ở khả năng giám sát realtime tại lần kiểm này |
| SoftAP | Chủ thiết bị xác nhận thấy màn hình có hai dòng mã. Android thấy SSID AnTam-ESP32_001-Setup sau làm mới quét. | PARTIAL, chờ xác thực portal, scan và phục hồi |

Trạng thái HOT/MANUAL, DHT OK, MQ-2 AO 4095, Flame=false và ba cờ tải OFF thuộc mẫu cuối ngày 28/12. Phải có mẫu mới để kết luận trạng thái ESP32 hiện tại. Bằng chứng MQTT, REST/WebSocket và FCM đã đạt trong đợt trước vẫn được lưu theo mốc kiểm tra.

Ưu tiên dùng một mạng 2,4 GHz đã được chủ thiết bị cho phép, xác thực tại portal và bảo toàn hồ sơ hiện có. Khi đường truyền trở lại, đối chiếu phiên broker, hai lần đọc telemetry có timestamp tiến, frame mới của WebSocket và badge Android/Web. Ca BLE Wi-Fi scan 0/4 trong hồ sơ trước còn mở, cần xác minh image runtime và log xác định giai đoạn lỗi.

Ca FCM qua OS trước đây đã thấy foreground, background, khóa màn hình và phục hồi Wi-Fi. Swipe, deep-link, âm/rung và dedupe tầng ứng dụng giữ giới hạn theo báo cáo FCM. HW-01–06 giữ điều kiện thử an toàn và bằng chứng thực tế theo ma trận.

[Bằng chứng đã lọc](evidence/PHASE9_RECHECK_2026-12-29.json) · [Ma trận](MASTER_ACCEPTANCE_MATRIX.csv) · [Nghiệm thu ban đầu](PRODUCTION_END_TO_END_REPORT.md) · [Cloudflare List Worker Deployments](https://developers.cloudflare.com/api/workers/deployments/methods/list/)

## Khôi phục qua Wi-Fi B

Chủ thiết bị xác nhận OLED hiện «An Tam WiFi Setup» và có nhãn mật khẩu SoftAP. Android thấy điểm phát trong lần quét mới. Chủ thiết bị báo đã nhập mã và cấu hình Wi-Fi, rồi bấm «Lưu và kết nối» nhưng chưa thấy phản hồi. Probe sau thao tác vẫn không thấy MQTT session hoặc mẫu mới. Chưa xác định lỗi nằm ở phản hồi portal, kết nối STA hay điều kiện khác.

Chủ thiết bị cho phép bật cấu hình Windows Mobile Hotspot B hiện có ở 2,4 GHz và giữ khi ESP32 phục hồi. B được lưu từ ca Multi-WiFi trước. Hotspot chuyển từ Off/Auto sang On/2,4 GHz và có một client. Probe ổn định thấy một phiên ESP32_001, event DEVICE_ONLINE, ReceivedAt tiến qua nhiều hàng và tuổi mẫu cuối khoảng 5,9 giây theo ngày HTTP của Supabase. Android hiện «Đã kết nối». Mẫu mới báo NORMAL/AUTO, DHT OK, Flame=false và ba cờ tải OFF. Trang Web mở được màn hình đăng nhập. Phép kiểm frame WebSocket xác thực mới cần phiên Web hợp lệ.

## FCM và Smart Connectivity

Android ghi nhận một notification TEST nền riêng cho thiết bị qua NotificationRecord sau 707 ms. Việc mở shade chưa chọn được đúng mục TEST, nên deep-link và callback UI vẫn chưa xác nhận. Công cụ khởi động lại riêng ứng dụng để liên kết đăng ký FCM và có thể kết thúc màn hình BLE đang mở. Sau đó An Tâm được mở lại và các cờ Wi-Fi, dữ liệu di động, Bluetooth khớp trước thử.

Trong trạng thái NORMAL sau phục hồi, Android phát hiện đúng ESP32 và firmware cho mở phiên BLE đến lời nhắc mã OLED. Chủ thiết bị nhập mã OLED tại chỗ và ứng dụng vào màn hình đã xác thực. Quét 0/3 khi Android có Internet, mỗi lần quan sát kết quả khoảng 9,0–9,5 giây. Hai lần lặp hiện thông báo ứng với phase failed. Chỉ Android được đưa offline, đã xác nhận không default network và Bluetooth vẫn bật. Phiên đang mở đọc lại được trạng thái MQTT online qua GATT, thêm một lần scan trả failed. Đóng phiên qua nút Kết thúc phiên, Wi-Fi Android được bật lại và default network trở lại.

Trong mã đang quản lý, Wi-Fi Scan gộp lỗi bắt đầu và lỗi hoàn tất về cùng phase failed. Dòng log được lọc theo ứng dụng không có mã driver. Phải xác định image runtime và ghi riêng giá trị trả về của WiFi.scanNetworks và WiFi.scanComplete trong điều kiện an toàn để xác định nguyên nhân. Các lượt này không ghi hay xóa hồ sơ ESP32.

Sau khi đóng phiên BLE và khôi phục Wi-Fi Android, lần đọc cuối vẫn thấy một phiên MQTT, sample timestamp tiếp tục tiến và hotspot B có một client. Ảnh badge Android đã cắt nằm trong evidence/android-recovered-badge.png của gói bàn giao.
