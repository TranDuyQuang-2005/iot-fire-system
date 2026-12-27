# Kiến trúc nhiều nhà, phòng và thiết bị

Mô hình đề xuất `User → HomeMembership → Home → Room → Device → Sensors / Actuators / Telemetry / Event / Command / DeviceHealth`. Device ID bất biến và duy nhất. Backend tra device để resolve tenant, không tin HomeId tự khai từ payload. Kiểm membership và grant tương ứng trước mọi lệnh và truy cập.

Chủ nhà quản trị membership, Operator điều khiển thiết bị đã cấp và Viewer đọc dữ liệu. Các grant room/device là bước mở rộng. SQLite dùng home/room/role, ACL in-process và terminal command thử nghiệm. Các bảng mới chưa được đưa vào production.

Dashboard đề xuất tổng quan nhiều nhà, phòng, trạng thái và tuổi dữ liệu mỗi thiết bị, feed cảnh báo và lịch sử có bộ lọc. Khi chỉ một thiết bị, route mặc định vẫn mở dashboard hiện hữu. Với nhiều thiết bị, chọn Home/Room/Device trong tầng điều hướng sau. Event, watermark, command và kết nối độc lập theo thiết bị.
