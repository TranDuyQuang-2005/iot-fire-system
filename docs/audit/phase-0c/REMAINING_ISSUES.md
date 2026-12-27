# Phase 0C · Hạng mục còn mở

| Hạng mục | Trạng thái | Điều kiện tiếp theo |
|---|---|---|
| F02 GPIO/relay, timing, bàn tải | UNVERIFIED | Duyệt môi trường và chạy HW-01/02/03. |
| F05 đầy cả journal và staging | POLICY_APPROVAL_REQUIRED | Chủ dự án chọn chính sách chịu đầy sau khi có số liệu HW-06. |
| F05 power cut, jitter và wear | UNVERIFIED | Đo theo HW-04/05/06, kể cả trước commit và quá trình GC. |
| F05 ACL thật và FCM | UNVERIFIED | Broker staging theo device/TLS; Android foreground/background. |
| F11 Native WebView và quy trình kiểm tra hiện trường | UNVERIFIED | Thiết bị thật và người có quyền trong môi trường được phê duyệt. |
| F16 SQL Server và HA ingress | UNVERIFIED | Chạy migration/restart staging, kiểm delivery cạnh tranh, failover và bootstrap epoch. |
| Bí mật từng xuất hiện trong log cũ | Chờ xác minh phạm vi | Chủ hệ thống đánh giá log cũ và duyệt rotation nếu cần. |

Phase 1B nên lấy số đo ESP32 và Android trước khi đặt chỉ tiêu; sau đó thử broker và database staging với nhiều thiết bị, phân quyền Home/Room/Device và chuẩn bị workflow cấp lại epoch.
