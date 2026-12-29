# FCM một điện thoại

**Kiểm lại ngày 29/12/2026.** Một TEST nền đi đúng Android đã liên kết đăng ký, trả HTTP 200 và ghi NotificationRecord sau 707 ms từ lúc gửi theo polling ADB. Không chọn được đúng mục trong shade, chưa xác minh app callback hoặc deep-link. App được mở lại và các cờ Wi-Fi, dữ liệu di động và Bluetooth khớp trước thử. [Kiểm tra ngày 29/12/2026](PRODUCTION_RECHECK_2026-12-29.md)

Cùng APK production 1.3.0/6, Firebase project khớp, app có native messaging service và Capacitor. Kiểm unique đăng ký active theo model và timestamp đăng ký tăng ngay sau khi mở lại đúng app qua ADB. OAuth Firebase v1 và token giữ trong bộ nhớ của công cụ. Gửi TEST riêng vào channel system, dùng payload notification/data và cho phép Android notification delegation. Không fire alert, topic hoặc fanout.

| Ca | HTTP và dấu nhận trên Android | Kết quả |
|---|---|---|
| Foreground | 200, NotificationRecord khớp package/tag, quan sát sau khoảng 6,14 s | PASS_REAL ở tầng Android OS |
| Background | 200, NotificationRecord khớp, khoảng 0,37 s | PASS_REAL |
| Màn hình khóa | keyguard xác minh, 200 và record khớp, khoảng 4,39 s | PASS_REAL |
| Offline rồi Wi-Fi trở lại | Đã xác minh không default network, 0 record lúc offline. 200 và record lúc 9,40 s sau gửi, xấp xỉ 4,79 s sau lệnh bật Wi-Fi | PASS_REAL, chưa đo latency sau khi DHCP/GMS xác nhận link |
| Force Stop | Package stopped=true, 200, không thấy đúng marker trong 23 s, TTL 18 s, sau đó mở lại app | PASS_REAL về quan sát riêng hành vi stopped, không tính như delivery |
| Trùng tag | Hai request 200, cuối cửa sổ có một NotificationRecord khớp tag | PARTIAL, xác minh coalescing OS, chưa xác minh hai callback hay dedupe trong UI |
| Deep-link | Công cụ mở shade trong ca riêng nhưng không khớp vị trí chính xác của marker cũ | UNVERIFIED |
| Vuốt đóng | Cần xác minh app rời Recents nhưng package không stopped | Cần bằng chứng riêng |
| Âm thanh / rung | Channel system importance 3, cấu hình support rung và sound | Cần xác nhận cảm nhận thực tế nếu chưa có |

Thời gian trên là từ lúc gửi đến lúc lần đầu nhìn thấy record qua polling, có overhead ADB. Logcat theo PID không cho marker Firebase/Capacitor dương. Các lượt cũ với proxy DENY không quan sát được thông báo, lượt mới ALLOW có record; ngày, phiên kết nối và các điều kiện khác cũng thay đổi. Chưa xác lập nhân quả từ cờ proxy hoặc nguyên nhân chính xác của lượt cũ. Thông báo TEST trực tiếp chứng minh transport và OS record, còn pipeline Worker fire/test, JS callback và navigation phải nghiệm thu bằng đối chứng riêng. [Android FCM receive](https://firebase.google.com/docs/cloud-messaging/android/receive-messages) · [Hồ sơ cũ](../../audit/smart-connectivity-real-device/FINAL_FIX_FCM_ACCEPTANCE.md)
