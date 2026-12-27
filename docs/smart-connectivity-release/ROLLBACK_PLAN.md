# Rollback

Worker 63a19e40-f7c9-4ac5-a77f-7cd418c111f2. Firebase Hosting release 1798226338448000 theo Production Preflight. PostgreSQL cần logical dump, SHA-256 được đối chiếu, restore thử và kiểm schema trước migration. EMQX cần ảnh cấu hình ACL/connector đã lọc bí mật trước thay đổi. Phiên này không đổi các thành phần cloud.

ESP32 giữ ảnh DPAPI nguyên bản từ phiên trước và bản watchdog staging dùng đúng layout. Sau khi cách ly tải và xác nhận flash hiện tại, ưu tiên rollback app0 trong cùng layout, bảo toàn NVS/outbox/pump fence. Firmware BLE bench cần layout khác; kế hoạch chuyển phân vùng và diễn tập khôi phục phải được duyệt riêng trước mọi ghi flash.

Android ký cùng lineage. Nếu cần sửa sau khi đã cài, phát hành bản sửa tiến có versionCode cao hơn để giữ dữ liệu ứng dụng.
