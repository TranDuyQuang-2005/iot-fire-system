# Rollback

Giữ Worker 63a19e40-f7c9-4ac5-a77f-7cd418c111f2, Hosting release 1798226338448000 theo checkpoint và backup DPAPI flash 4 MiB. Đã xác minh lại ảnh checkpoint và đọc phân vùng trong bộ nhớ. Chưa thay đổi layout hoặc ghi flash.

Trước migration production, backup và restore đúng dữ liệu thật trong instance cô lập. Khi chuyển Worker, giữ version và bindings cũ để rollback. Muốn hoàn tác bản cập nhật ACL EMQX, xóa duy nhất quyền Subscribe Allow của iot_device cho iot/fire/device/ESP32_001/event-ack, kiểm bốn quyền gốc theo báo cáo và chạy lại SUBACK. Flash ESP32 chỉ khi biết slot khởi động, giữ các offset dữ liệu và có bản lưu ứng dụng hiện hành. Android rollback bằng bản sửa tiến versionCode lớn hơn với cùng cert khi đã cài.
