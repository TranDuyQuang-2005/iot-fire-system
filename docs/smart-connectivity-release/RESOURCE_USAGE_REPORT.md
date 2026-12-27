# Tài nguyên firmware

| Toolchain và cấu hình | Program | Flash app | RAM tĩnh | Trạng thái |
| --- | --- | --- | --- | --- |
| PlatformIO SoftAP/Multi‑WiFi | 1.027.033 B | 1.310.720 B | 55.096 B | PASS build fixture |
| PlatformIO BLE trên layout hiện tại | 1.784.869 B | 1.310.720 B | 68.040 B | FAIL khi so với phân vùng hiện tại |
| PlatformIO BLE bench | 1.784.869 B | 3.145.728 B | 68.040 B | PASS build fixture, giữ ngoài bo hiện tại |
| Arduino ESP32 Core 3.3.12 SoftAP/Multi‑WiFi | 1.136.234 B | 1.310.720 B | 57.556 B | PASS build fixture |
| Arduino ESP32 Core 3.3.12 BLE bench | 1.873.322 B | 3.145.728 B | 72.632 B | PASS build fixture, giữ ngoài bo hiện tại |

Các số trên không bao gồm heap cấp phát khi BLE và Wi-Fi hoạt động đồng thời. Chưa đo scheduling jitter, heap đáy, stack watermark, latency NVS hoặc áp lực trang NVS trên bo. Ngưỡng Flash ở đây là giới hạn một partition app, không phải tổng chip 4 MiB.
