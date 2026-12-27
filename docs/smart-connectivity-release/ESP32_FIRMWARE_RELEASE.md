# Firmware ESP32

COM7 được hệ điều hành nhận. Checkpoint caa654aa ghi ESP32-D0WD-V3 rev. 3.1, flash 4 MiB, app0 0x10000 kích thước 0x140000 và NVS 0x9000. DPAPI đã đối chiếu trong Production Release Final; ảnh nguyên bản hash cd6c2581d0dc68ebfb41db1920d09643dfb4608974aff0fea71e8c3f0f34651e. Checkpoint cũ firmware watchdog giữ nguyên trên thiết bị.

Commit firmware e924907 và b757bef. Build fixture dùng MQTT target mqtt.invalid, TLS bật và không có credential. SHA-256 của các binary build được nằm trong manifest. Artifact fixture bàn thử không dùng cho hoạt động production. Chưa có binary production với thông tin MQTT được xác minh. Không erase, rewrite partition hoặc nạp ESP32 trong phiên này.
