# Xác minh an toàn trước khi nạp ESP32

**Kết luận tại checkpoint 062b4a8: chưa đủ bằng chứng để reset hoặc nạp cụm thiết bị đang lắp.** Không thay đổi trạng thái nguồn, đấu nối hoặc phần cứng.

| Đầu ra | Pin theo firmware và pin map | Mức ứng dụng | Trạng thái mặc định của chip |
| --- | --- | --- | --- |
| Relay bơm | GPIO21 | HIGH bật, LOW tắt | Bộ đệm đầu ra tắt trong và sau reset. |
| Relay quạt | GPIO25 | HIGH bật, LOW tắt | Bộ đệm đầu ra tắt trong và sau reset. |
| Còi | GPIO19 | HIGH bật, LOW tắt | Bộ đệm đầu ra tắt trong và sau reset. |

Bảng 8 của Espressif ghi trạng thái mặc định của chip. Mức thực tế ở ngõ vào mạch tải còn phụ thuộc mạch bên ngoài. `setup()` của An Tâm đặt ba đầu ra về LOW sau khi ứng dụng bắt đầu. Chưa có phép đo cấp bo cho giai đoạn reset, ROM boot, bootloader và nạp. [Espressif ESP32 Hardware Design Guidelines, bảng 8](https://documentation.espressif.com/esp-hardware-design-guidelines/en/latest/esp32/esp-hardware-design-guidelines-en-master-esp32.pdf#page=18)

README, pin map và hồ sơ kiểm thử cũ xác nhận cách gán chân bơm/quạt. Đã tìm trong repo, workspace và hồ sơ bàn giao hiện có. Chưa tìm thấy sơ đồ đấu dây của cụm, ảnh nhận ra mã relay/driver, tài liệu tiếp điểm NO/NC, đường cấp nguồn cho còi, hoặc sơ đồ xác nhận cơ chế khóa độc lập. Lần xác nhận cách ly của bàn thử lịch sử áp dụng cho cấu hình ở thời điểm đó. Windows hiện nhận CP210x tại COM7, chưa đọc danh tính chip trực tiếp trong phiên này.

Chỉ liệt kê cổng từ hệ điều hành. Không mở COM7 để lấy Serial mới vì cách mạch auto-reset của cụm thực tế nối DTR/RTS với EN/GPIO0 chưa được xác minh. Tài liệu Espressif ghi nhận driver có thể đổi DTR/RTS khi mở cổng. [Espressif esptool về automatic bootloader](https://docs.espressif.com/projects/esptool/en/latest/esp32/advanced-topics/boot-mode-selection.html#automatic-bootloader)

Hai slot OTA phục vụ bố trí flash và khả năng phục hồi. Rà source PlatformIO và Arduino chưa thấy đường cập nhật OTA từ xa có thể dùng trên cụm này. Chuyển sang image mới vẫn cần khởi động lại. Cờ software giữ bơm OFF và các lệnh điều khiển ứng dụng chỉ có hiệu lực khi firmware đang chạy, không cung cấp khóa tải cho giai đoạn đó.

## Phương án bảo trì ít can thiệp

Ưu tiên điểm ngắt nguồn tải hoặc khóa bảo trì phần cứng sẵn có và thao tác được từ bên ngoài, nếu cụm có trang bị. Cần sơ đồ hoặc nhãn nguồn cùng thông tin xác nhận đường bảo vệ bao phủ **cả bơm, quạt và còi**, ESP32 vẫn có nguồn bảo trì riêng, và nguồn USB không cấp ngược về tải. Cơ chế cần giữ hiệu lực suốt reset, ROM boot, thao tác ghi và khởi động lại. Nếu có sơ đồ hoặc ảnh từ bên ngoài, ảnh chỉ dùng để nhận diện phần cứng và đường cấp nguồn. Điều kiện cách ly trên chính thiết bị cần được người có mặt xác nhận trước thao tác.

Chưa xác minh được điểm ngắt hoặc khóa đạt yêu cầu. Không phát lệnh actuator, không vào ROM, không reset và không nạp.
