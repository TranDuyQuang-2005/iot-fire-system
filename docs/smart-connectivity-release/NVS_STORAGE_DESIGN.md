> Hồ sơ kế thừa từ checkpoint 599765c. Luồng tự mở phiên, Android 1.3.0 và kết quả mới được ghi trong [báo cáo provisioning](AUTOMATIC_PROVISIONING_REPORT.md) và [ma trận nghiệm thu](WIFI_BLE_ACCEPTANCE_REPORT.md).

# NVS

Firmware mở namespace antam-net, key profiles version 1. Các profile được kiểm giới hạn, tính hợp lệ và trùng SSID, rồi ghi trọn một blob qua Preferences. Một bản sao RAM nhận thay đổi trước. Chỉ cập nhật cấu hình hoạt động sau khi putBytes trả đúng kích thước. Nếu schema chưa nhận diện hoặc ghi lỗi, đường provisioning từ chối lưu và giữ hồ sơ hiện có.

Lần đầu đọc cấu hình STA đã có trong driver trước khi chuyển driver sang WIFI_STORAGE_RAM. Chỉ nhập làm hồ sơ đầu sau GOT_IP hợp lệ. Legacy compile-time dùng làm dự phòng nếu driver chưa có hồ sơ. Hồ sơ rỗng đã được lưu là trạng thái hợp lệ sau khi người dùng xóa mạng cuối. Firmware giảm lần ghi last-success bằng khoảng đo ổn định và so sánh dữ liệu thay đổi.

Namespace Wi-Fi tách khỏi durable outbox, pump fence và boot epoch. Dùng chung phân vùng NVS 20 KiB theo checkpoint, nên còn cần thử áp lực và cắt nguồn. Không bật eFuse/flash encryption. NVS của thiết bị này vẫn cần kiểm soát quyền tiếp cận vật lý. [Espressif NVS](https://docs.espressif.com/projects/esp-idf/en/v4.4.7/esp32/api-reference/storage/nvs_flash.html)
