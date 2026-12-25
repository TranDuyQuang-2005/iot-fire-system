# Build firmware và khả năng tái lập

Phase 0B ghi nhận manifest `platform = espressif32` để resolver chọn 9.0.0. Windows gặp lỗi giải nén gói toolchain trong staging dài. Bản 6.12.0 từng build thành công ở môi trường tương thích Phase 0B; Phase 0C pin bản này cùng dependency dùng thực tế. PlatformIO dùng Arduino-ESP32 2.0.17 và Xtensa 8.4.0. Arduino CLI 1.5.1 build với core 3.3.12. Hai framework khác phiên bản cần so sánh hành vi và nghiệm thu chung.

| Đích | Phiên bản | Program B | RAM tĩnh B | Binary B | SHA-256 |
|---|---|---:|---:|---:|---|
| Arduino CLI | Arduino CLI 1.5.1 / ESP32 core 3.3.12 | 1,075,930 | 55,052 | 1,076,080 | `154713b37129830553e916cd4bf2970159bcc69cca767927f6126b60661386d0` |
| PlatformIO | espressif32 6.12.0 / ESP32 core 2.0.17 | 968,049 | 52,288 | 974,624 | `ddd90ee8c105de9807ffd002033e5b972e6651c1149b9e63a40e0586d0a89f13` |

Tái lập trên Windows bằng thư mục staging ngắn và header thử nghiệm từ mẫu tương ứng của repo. Arduino CLI cài `esp32:esp32@3.3.12` cùng thư viện Adafruit, PubSubClient và ArduinoJson đã pin trong `evidence/platformio.ini` rồi chạy `arduino-cli compile --fqbn esp32:esp32:esp32 <sketch-dir>`. PlatformIO dùng `pio run -d firmware` sau khi đặt header fixture. So sánh hash, toolchain và log dung lượng; khác filesystem/build environment có thể ảnh hưởng byte output. SHA trên xác định chính xác artifact đã build lần này; chưa xác minh tái lập bit-for-bit độc lập. Artifact firmware không cần để xem hồ sơ.
