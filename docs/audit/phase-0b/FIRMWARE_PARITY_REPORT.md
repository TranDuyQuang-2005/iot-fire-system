# Phase 0B · Đối chiếu và build firmware

Ba cặp tệp lõi khớp byte. GPIO, polarity và bảy state giữ nguyên.

| Tệp | SHA-256 |
| --- | --- |
| firmware/src/main.cpp ↔ arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino | a8dd1cd525227fefbc27edf4657c46e375f4fad439aeb30def6fa9750352bf2e |
| firmware/include/config.h ↔ arduino/IotFireSystem_ArduinoIDE/config.h | 120e3f1ef3722a0ad50b9d5e27acd7aa70681bc811858b624edc4a75c96d0074 |
| firmware/include/types.h ↔ arduino/IotFireSystem_ArduinoIDE/types.h | 75be7b5e91a3d03d73859d6df3254eaa2cfafe09febdc2362a2f83a95c7bbbd7 |

| Công cụ | Kết quả compile | Artifact / giới hạn |
| --- | --- | --- |
| Arduino CLI 1.5.1 từ IDE 2.3.10, ESP32 Arduino core 3.3.12, esp32:esp32:esp32 | BUILD_OK | 1055376 byte · SHA-256 5c8275ed65c5684e60f1f21c5134884103888b3c3e1ce905a088c410fcc8ef63 |
| PlatformIO Core 6.2.0 và manifest chuẩn | BLOCKED | Manifest chưa pin làm Core chọn espressif32 9.0.0. Gói toolchain RISC-V lỗi giải nén trên đường dẫn Windows dài; không đổi manifest dự án. |
| PlatformIO Core 6.2.0 và espressif32 6.12.0 trong project compile thử | BUILD_OK | 950208 byte · SHA-256 47f7823e4e914c855fcdaefcc5411b8d0b3b39ea1015a3fb57133e84ec21c58c. Framework Arduino ESP32 2.0.17, Xtensa 8.4.0. Compile dùng staging path ngắn và header fixture, không sửa manifest. DHT 1.4.7, Unified Sensor 1.2.0, GFX 2.0.1, SH110X 2.1.15, PubSubClient 2.8.0 và ArduinoJson 7.4.3; RAM 14,5%, flash 72,0%. |
| MSVC và ArduinoJson 7.4.3 | REGRESSION_PASS | 108 assertion host |

Arduino dùng PubSubClient 2.8, DHT 1.4.7, ArduinoJson 7.4.3, BusIO 1.17.4, GFX 1.13.0, SH110X 2.1.15 và Unified Sensor 1.1.15 trong cache QA. Chỉ compile với header loopback, giữ binary ở work riêng. ZIP không chứa binary, APK hoặc cấu hình xác thực. Compile không xác minh firmware đang flash hoặc độ trễ thật.
