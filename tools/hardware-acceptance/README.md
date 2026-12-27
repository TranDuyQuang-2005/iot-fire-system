# Nghiệm thu ESP32 và Android staging

Chạy từ worktree thử nghiệm đã tích hợp Phase 1B và 2A. Tạo thư mục riêng ngoài Git cho mật khẩu, CA, firmware và bản sao lưu. `Enter-WifiConsole.ps1` lưu Wi-Fi bằng Windows DPAPI. `Build-PrivateFirmware.ps1` build PlatformIO staging và in hash. Firmware có credentials, nên chỉ chia sẻ manifest.

## ESP32 và rollback

Chỉ đọc ROM hoặc nạp sau khi xác nhận đúng board và tải thật đã cô lập. `backup_esp32.py` sao lưu và xác minh ảnh flash dưới tài khoản Windows hiện tại. `flash_app.py` kiểm layout đang dùng, SHA-256 của backup, binary mới và đầu image đã cài trước khi ghi app0 đã phê duyệt. Dùng `serial-watch.py` để xem các dòng trạng thái đã lọc.

Để rollback firmware, xác minh lại SHA-256 ảnh flash đã giải mã trong thư mục riêng, trích đúng phân vùng app0 theo manifest và kiểm SHA-256 vùng trích. Với bố cục tại bàn thử COM7, vùng này bắt đầu ở `0x10000` và dài `0x140000`. Chỉ thực hiện sau xác nhận lại tải cô lập và hash rollback. Dùng công cụ ghi app0 với binary rollback và chỉ định `--installed-binary` cùng `--installed-sha` cho bản hiện tại. Cách này để firmware cũ đọc NVS đang có. Chỉ cân nhắc ghi đè NVS riêng nếu phát hiện bất tương thích và được phê duyệt.

## Bench và Android

1. Build backend Debug .NET 9 và cài dependency từ lockfile `tools/phase-1b/package-lock.json` bằng `npm ci` trong thư mục thử. Frontend cần dependency đã khóa để tải client SignalR. `Start-Bench.ps1` nhận đường dẫn đến các dependency và thư mục riêng. Bench dùng loopback cho API 48765 và broker 48766, bật PG tạm thời và tắt Firebase.
2. Dùng endpoint TLS riêng đã phê duyệt cho ESP32 ngoài LAN. Giữ credential broker riêng. Chỉ đặt `-ClockOffsetSeconds` khi có số đo sai lệch, với dấu bằng giờ ESP32 trừ giờ máy staging. Cấu hình này giữ nguyên cửa sổ độ mới và chỉ áp dụng cho mã bo staging đã đăng ký. `-Hybrid` chờ ESP32 thật vào PostgreSQL rồi chạy các nhóm 1, 5, 20 và 100.
3. Build Android với cấu hình Angular `hardwareStaging`, dùng APK package `com.iotfire.monitoring.staging` và xác minh hash trước khi cài qua USB. Dùng ADB reverse `tcp:48765` trên đúng thiết bị. `Test-Android.ps1` có `-DeviceCode`, `-Mode Presentation` cho kiểm tra giao diện và `-Mode Offline` để quan sát dashboard khi dừng bench.
4. Chỉ tạo marker `COLLECT_REAL_30S` sau khi chủ dự án phê duyệt một cửa sổ lấy mẫu MQTT. `normalize_real_bench.py` kiểm schema và ghi bản bút danh. Đối chiếu trace thường bằng `compare_normal_trace.py` với host `twin_host.cpp` build từ cùng nguồn firmware. Kết quả chỉ bao phủ điều kiện có trong trace đã thu.
5. Gỡ endpoint mạng tạm thời, tạo đúng marker `-StopFile` để dừng các dịch vụ bench và gỡ riêng ADB reverse 48765. Giữ binary riêng và bản sao lưu cục bộ để rollback.
