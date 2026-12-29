# Nghiệm thu BLE offline

Kế thừa BLE discovery, kết nối GATT, xác thực OLED và nhánh từ chối mã sai. Phase 9 xác nhận Android có Bluetooth nhưng không có default route vẫn đọc được MQTT online qua phiên đã xác thực, đóng phiên và khôi phục kết nối Android. Lượt scan offline 0/1.

Mốc hiện tại chưa có lượt đầu-cuối gồm mở app khi Android offline, bắt đầu phiên mới, xác thực, quét, nhập một profile thử, nhận kết quả và xác minh ESP32 online. Ca này phụ thuộc khắc phục quét, mạng được phép và quy trình phục hồi. Cập nhật cấu hình qua BLE bằng SSID nhập tay có thể thực hiện độc lập với scan khi đã được phép chuyển mạng. [Nguồn](../phase-9/SMART_CONNECTIVITY_FINAL_REPORT.md)
