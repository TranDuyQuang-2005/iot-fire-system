# FINAL FIRMWARE RELEASE REPORT

## Phát hành An Tâm 1.3.1

Build af01c21 dùng cấu hình EMQX production qua TLS 8883 cho ESP32_001. Binary 1303520 byte trong slot 1310720 byte, căn sector 1306624 byte và còn 4096 byte. SHA-256 binary 3ea8079cf4cff0ad9ee7c10bfbd617a7239cdf68f18a043403699c1ca659b1d7. Arduino core 2.0.17, PlatformIO espressif32 6.12.0, esptool 4.9.0.

BIN, ELF và cấu hình chỉ nằm trong kho nội bộ có giới hạn truy cập. Bản ZIP chứa checksum và manifest. Rollback từ snapshot DPAPI COM7 của chính máy, xem báo cáo flash.

Trạng thái ghi flash FLASH_VERIFIED. Build runtime do ESP32 trả về qua BLE af01c21.
