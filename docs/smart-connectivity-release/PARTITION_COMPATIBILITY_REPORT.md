# Phân vùng ESP32 4 MiB

Đã giải mã và đối chiếu SHA-256 của ảnh DPAPI COM7 checkpoint: cd6c2581d0dc68ebfb41db1920d09643dfb4608974aff0fea71e8c3f0f34651e. Từ bảng phân vùng trong ảnh đã xác minh:

| Tên | Offset | Byte |
| --- | ---: | ---: |
| nvs | 0x9000 | 20.480 |
| otadata | 0xe000 | 8.192 |
| app0 | 0x10000 | 1.310.720 |
| app1 | 0x150000 | 1.310.720 |
| spiffs | 0x290000 | 1.441.792 |
| coredump | 0x3f0000 | 65.536 |

Nguồn trên là ảnh checkpoint. Phiên này chỉ đọc Serial khi bo chạy, chưa đưa bo vào bootloader để xác nhận trực tiếp bảng phân vùng đang nạp. PlatformIO đầy đủ vừa slot hiện có. Layout giữ hai slot OTA, NVS, metadata, filesystem và coredump. Chưa có lý do để chuyển Huge App. Biên dư cần được kiểm lại với binary production có CA và cấu hình thật trước khi nạp.

[Espressif partition tables](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-guides/partition-tables.html)
