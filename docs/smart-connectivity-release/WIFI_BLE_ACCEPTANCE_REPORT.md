# Ma trận Smart Connectivity

| ID | Kịch bản | Kết quả và phạm vi |
| --- | --- | --- |
| SC-01 | Khởi động với Wi-Fi đã lưu | PASS host cho thứ tự hồ sơ kế thừa. BLOCKED bo. |
| SC-02 | Không có hồ sơ | PASS host cho điều kiện đủ mở phiên. BLOCKED bo. |
| SC-03 | Tất cả mạng đã lưu thất bại | PASS host chính sách; BLOCKED RF thật. |
| SC-04 | Tự bật SoftAP | PASS build đường gọi; BLOCKED Captive Portal thật. |
| SC-05 | Tự mở cửa sổ BLE | PASS build PIO; BLOCKED Android/bo thật. |
| SC-06 | Không cần nút vật lý | PASS rà luồng phần mềm; BLOCKED nghiệm thu thật. |
| SC-07 | Không cần USB Serial để đổi mạng | PASS build luồng điện thoại; BLOCKED Android/bo thật. |
| SC-08 | Đổi mạng khi online | PASS build app/native bridge; BLOCKED thiết bị thật. |
| SC-09 | BLE khi không có Internet | BLOCKED thiết bị thật. |
| SC-10 | Nhập sai mật khẩu | PASS host giữ hồ sơ cũ; BLOCKED thử mất kết nối thật. |
| SC-11 | Chuyển mạng đã lưu | PASS host fallback profile kế thừa; BLOCKED RF thật. |
| SC-12 | Hotspot | BLOCKED điện thoại thật. |
| SC-13 | Mất mạng tạm thời | PASS host cooldown; BLOCKED thử router. |
| SC-14 | Wi-Fi online, MQTT offline | PASS host không tự mở setup nếu STA online. |
| SC-15 | Mất BLE lúc cấu hình | BLOCKED thiết bị thật. |
| SC-16 | Hết hạn provisioning | PASS host và vòng millis; BLOCKED quan sát radio. |
| SC-17 | Yêu cầu sai quyền | PASS host ngân sách xác thực; BLOCKED thử đường GATT/HTTP thật. |
| SC-18 | Replay và nhiều phiên | PASS host giới hạn chủ phiên; UNVERIFIED replay trên RF. |
| SC-19 | Mất nguồn lúc lưu | BLOCKED bàn thử. |
| SC-20 | Bảo toàn NVS V3 | PASS so sánh source và layout checkpoint; BLOCKED thử mất nguồn thật. |
| SC-21 | MQTT reconnect | BLOCKED broker auth và bo thử. |
| SC-22 | Không lộ Wi-Fi credential | PASS rà tĩnh bề mặt ứng dụng; UNVERIFIED log RF/UART runtime. |
| SC-23 | Rule Engine khi provisioning | PASS rà ranh giới task và cờ an toàn; BLOCKED GPIO/relay thật. |
| SC-24 | Watchdog và tài nguyên | PASS link tĩnh PIO; BLOCKED coexistence và số đo động. |
| SC-25 | Wi-Fi, MQTT, fresh telemetry | PASS rà trạng thái và TTL UI; BLOCKED E2E production. |

PASS host/build chỉ áp dụng phạm vi ghi trong bảng. Giữ các ca thiết bị thật và HW-01–06 ở trạng thái mở.
