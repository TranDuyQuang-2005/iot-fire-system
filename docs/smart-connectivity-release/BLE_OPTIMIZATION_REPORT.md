# Tối ưu BLE

Giữ ESP-IDF protocomm Security 1, PoP ngẫu nhiên hiển thị trên OLED và endpoint cấu hình đã xác thực. Chuyển riêng GATT sang NimBLE-Arduino 2.5.2, chỉ bật vai trò peripheral/broadcaster, tắt central/observer và giới hạn một kết nối. Logic cấu hình, Wi-Fi profile, TLS, outbox và bảo vệ phần cứng dùng cùng firmware.

| Build | Program bytes | Giới hạn slot hiện tại | Kết quả |
| --- | ---: | ---: | --- |
| PlatformIO ở checkpoint 599765c, Bluedroid | 1.784.869 | 1.310.720 | Không vừa |
| PlatformIO hiện tại, NimBLE | 1.290.405 | 1.310.720 | PASS build fixture |
| Arduino Core 3.3.12, phép đo chẩn đoán | 1.397.882 | 1.310.720 | Không vừa |
| Arduino Core 2.0.17, NimBLE 2.5.2 | 1.263.637 | 1.310.720 | PASS build fixture |

PlatformIO giảm 494.464 byte, còn 20.315 byte theo program-size. Map cũ ghi khoảng 579.556 byte phần flash từ libbt.a. Map mới giữ một phần shim điều khiển radio từ libbt.a và chuyển phần host sang NimBLE. libbtdm_app.a vẫn cung cấp controller. Xem số liệu map kèm hồ sơ. Đây là kích thước tĩnh; heap đáy, stack, coexistence và watchdog còn cần đo trên bàn.

[Espressif protocomm 4.4](https://docs.espressif.com/projects/esp-idf/en/release-v4.4/esp32/api-reference/provisioning/protocomm.html) · [NimBLE-Arduino 2.5.2](https://github.com/h2zero/NimBLE-Arduino/tree/2.5.2)
