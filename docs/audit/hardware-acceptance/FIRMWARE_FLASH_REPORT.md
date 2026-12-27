# Build, rollback và flash ESP32

ESP32-D0WD-V3 rev. 3.1, 4 MB flash, CP210x COM7. Target `esp32dev` xác minh tương thích với kiến trúc và layout đã đọc. Arduino CLI 1.5.1 và PlatformIO Core 6.2.0 có sẵn. Chọn PlatformIO với platform pin 6.12.0, Arduino core 2.0.17, do có manifest lock và artifact Phase 0C để đối chiếu. Firmware và sketch nguồn trùng theo SHA; giữ Rule V3, state, ngưỡng 32/30°C và F02/F11.

Build thành công. Flash chương trình dùng 970.753 B / 1.310.720 B, RAM tĩnh 52.288 B / 327.680 B. Binary 977.328 B. Bản chứa secrets không được phân phối. Hash trong `evidence/ARTIFACTS.json`.

Đã đọc đủ 4.194.304 byte, mã hóa DPAPI theo tài khoản Windows và kiểm tra giải mã khớp SHA-256. Bản sao nằm trong thư mục riêng của máy; chỉ manifest được đưa vào ZIP.

Upload chỉ ghi app slot đã xác minh, bảo toàn bootloader, bảng partition, OTA selector và NVS. Công cụ đối chiếu hash, layout và vùng đầu image cũ trên đúng board trước khi ghi. Kết quả flash: Đã xác minh upload ứng dụng vào app0 ở 0x10000. Hai lượt đầu dừng ở preflight/cố tải lại stub vào vùng RAM đang dùng. Lần sau đã kiểm lại đầu app cũ trước ghi và dùng stub đã chạy. Không erase toàn flash. Tách hash firmware khỏi chứng cứ nạp thiết bị.

Bản đầu tái hiện Task Watchdog với IDLE0 bị bỏ đói khi mqtt-io chạy, sau đó có SW_CPU_RESET. Bản sửa cho client MQTT nhường một tick khi chưa có dữ liệu và hạ priority của mqtt-io về priority IDLE. Watchdog giữ hoạt động. Build hồi quy vượt qua, program 971.257 B, RAM tĩnh 52.288 B, binary 977.840 B. Đã xác minh lần nạp app0 cho bản sửa. Không quan sát watchdog/reset trong phiên Serial sau nạp.
