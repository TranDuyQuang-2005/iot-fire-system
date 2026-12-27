# Tài nguyên

| Cấu hình | Program | RAM tĩnh | App slot |
| --- | ---: | ---: | ---: |
| PlatformIO đủ SoftAP, Multi-WiFi, NimBLE | 1.290.405 B | 64.496 B | 1.310.720 B |
| PlatformIO fallback SoftAP/Multi-WiFi | 1.028.569 B | 55.120 B | 1.310.720 B |
| Arduino Core 3.3.12, phép đo NimBLE chẩn đoán | 1.397.882 B | 67.256 B | 1.310.720 B |
| Arduino Core 2.0.17, NimBLE 2.5.2 | 1.263.637 B | 64.384 B | 1.310.720 B |
| PlatformIO cấu hình MQTT production | 1.293.449 B | 64.496 B | 1.310.720 B |

Xem manifest để biết SHA-256 và chiều dài image, khác với program-size do container flash. Trên firmware mới, lệnh kỹ thuật WIFI STATS báo heap hiện tại, heap đáy, stack watermark của task mạng và trạng thái Wi-Fi/MQTT. Chưa đo các chỉ số động trên bo. Ecosystem PIO pin 6.12.0 và NimBLE 2.5.2.
