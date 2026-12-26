# Nghiệm thu ESP32 và điều kiện bàn thử

Chủ dự án đã xác nhận tải thật được cô lập và cho phép reset để kiểm ROM và sao lưu chỉ đọc. Xác minh qua COM7 nhận diện ROM và partition nvs, otadata, app0, app1, spiffs, coredump. NVS có địa chỉ 0x9000 và kích thước 20.480 B. Đối chiếu GPIO cấu hình với Phase 1B; chưa đo điện, polarity thực và jitter.

HW-01–06 vẫn UNVERIFIED ở lớp đo vật lý. Có telemetry thật vào staging. Các mẫu UART bình thường cho thấy state NORMAL/AUTO và cờ quạt/bơm/còi OFF. Các bước kích thích Flame giả lập, trace GPIO/relay, mất nguồn có kiểm soát và phép đo NVS cần người vận hành, fixture và mốc đầu vào được ghi nhận. Kế hoạch gốc ở Phase 0C.
