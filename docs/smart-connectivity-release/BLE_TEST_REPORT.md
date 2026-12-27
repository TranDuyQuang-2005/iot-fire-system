> Hồ sơ kế thừa từ checkpoint 599765c. Luồng tự mở phiên, Android 1.3.0 và kết quả mới được ghi trong [báo cáo provisioning](AUTOMATIC_PROVISIONING_REPORT.md) và [ma trận nghiệm thu](WIFI_BLE_ACCEPTANCE_REPORT.md).

# Ma trận BLE

BLE-01 đến BLE-15 đều **CHƯA THỰC HIỆN TRÊN THIẾT BỊ THẬT**. Build fixture chỉ xác minh compiler/linker và tài nguyên tĩnh.

| Nhóm | Cần nghiệm thu |
| --- | --- |
| BLE-01–05 | Discovery, chọn đúng bo, handshake PoP, scan Wi‑Fi, gửi đúng và sai mật khẩu. |
| BLE-06–10 | Bluetooth gián đoạn, nối lại bằng phiên hợp lệ, từ chối quyền, Bluetooth tắt, nhiều ESP32. |
| BLE-11–15 | Setup offline, timeout, từ chối phiên sai, dừng radio và đồng tồn tại Wi‑Fi/BLE dưới tải. |

Layout lớn dùng để build bench chưa được nạp. Pin map, heap động, stack high-water mark và watchdog cần theo dõi trước khi phát hành.
