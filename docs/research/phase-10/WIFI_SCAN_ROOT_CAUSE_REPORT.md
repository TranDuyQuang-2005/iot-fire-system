# Phân tích Wi-Fi Scan

Phase 9 ghi online 0/3 và Android offline 0/1 sau xác thực OLED. Hai lượt online lặp cho thấy ứng dụng nhận phase failed. Phase 10 kế thừa phép tái hiện này tới khi có ứng viên đã nạp và đủ điều kiện chạy hồi quy.

App gửi op scan qua GATT write/read, sau đó đọc state và các kết quả theo index. Plugin kiểm association của BluetoothGatt và characteristic đang chờ, kiểm độ dài theo MTU, giải mã rồi parse JSON. Endpoint này đọc giá trị characteristic, không có subscription notification hay giao thức tách fragment ứng dụng. Hệ điều hành và BLE stack xử lý các gói ATT. Lỗi parse/timeout có đường đóng phiên riêng. Ở ESP32, WiFi.scanNetworks và WiFi.scanComplete gộp lỗi bắt đầu và lỗi hoàn tất vào phase failed. Số 0 là danh sách rỗng hợp lệ.

Arduino-ESP32 2.0.17 đặt active min 100 ms và timeout nội bộ max_ms_per_chan × 20, tức 2.400 ms với tham số 120. ESP-IDF ghi rõ scan có thể bị từ chối khi STA đang kết nối. Source cũ cho phép một yêu cầu scan đến trong lúc connecting_ còn true. Ứng viên cô lập sửa xung đột đã xác định ở source: đợi association hiện tại kết thúc và chặn lượt association mới chen vào scan đã xếp hàng. Chưa có bằng chứng đây là nguyên nhân của các lượt fail khi ESP32 đang ổn định trên B. Thời gian quét và guard giữ theo baseline.

Instrumentation của ứng viên ghi ID, mã trả về ở hai mốc Arduino, mode, trạng thái STA/reconnect, elapsed, số mạng và heap, kích thước GATT đã mã hoá khi truyền. Arduino facade không trả esp_err_t gốc; nếu cần, ở bàn thử thu log driver cho từng lần start. ATT fragment count và kết quả parser chi tiết ở runtime còn thiếu; phiên bản Android hiện tại cung cấp loại lỗi giao diện và dấu GATT. Log chỉ ghi metadata, không ghi SSID hay nội dung payload.

Trước khi đóng I02 cần xác minh image đang chạy, đọc log theo ID để phân biệt start/complete/hiển thị, rồi đạt ba lượt liên tiếp online và ba lượt offline trên bo thật. Theo dõi heap, giữ session MQTT và xác minh rỗng khác lỗi, watchdog, kết thúc phiên.

[Arduino core 2.0.17](https://github.com/espressif/arduino-esp32/blob/2.0.17/libraries/WiFi/src/WiFiScan.cpp) · [ESP-IDF scan](https://docs.espressif.com/projects/esp-idf/en/v4.4.7/esp32/api-reference/network/esp_wifi.html#_CPPv419esp_wifi_scan_startPK18wifi_scan_config_tb) · [Phase 9](../phase-9/PRODUCTION_RECHECK_2026-12-29.md)
