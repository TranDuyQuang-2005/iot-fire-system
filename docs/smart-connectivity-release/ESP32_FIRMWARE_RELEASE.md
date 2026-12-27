# Firmware ESP32

BO mục tiêu ESP32-D0WD-V3, 4 MiB, COM7. Đã đối chiếu ảnh DPAPI từ checkpoint và giữ nguyên bảng phân vùng. Build đầy đủ PlatformIO nằm trong app0/app1 1.310.720 byte. Bản Arduino Core 2.0.17 cũng vừa slot khi chọn ESP32 Dev Module, sơ đồ phân vùng mặc định hai OTA slot và NimBLE-Arduino 2.5.2. Thư mục sketch có build_opt.h, đã kiểm build bằng Arduino CLI với cấu hình trong sketch.

Ứng viên PlatformIO dùng MQTT production TLS 8883, 1.293.449 byte program, 64.496 byte RAM tĩnh và image 1.300.032 byte. Image còn 10.688 byte trong một slot. Ứng viên và bản sao flash checkpoint được bảo vệ bằng DPAPI của Windows user hiện tại. Manifest ghi tên và SHA-256 trước/sau bảo vệ. Build trung gian có cấu hình riêng nằm trong vault giới hạn quyền Windows.

Chưa ghi flash, NVS hoặc OTA metadata. Flash sau khi xác minh HW-01–06, layout live, bản sao flash và chuỗi tích hợp tương ứng. Các image fixture trỏ mqtt.invalid chỉ dùng đo tài nguyên.
