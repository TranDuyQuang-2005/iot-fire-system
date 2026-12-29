# Nghiệm thu BLE offline

Kế thừa BLE discovery, kết nối GATT, xác thực OLED và nhánh từ chối mã sai. Phase 9 xác nhận Android có Bluetooth nhưng không có default route vẫn đọc được MQTT online qua phiên đã xác thực, đóng phiên và khôi phục kết nối Android. Lượt scan offline 0/1.

Mốc hiện tại chưa có lượt đầu-cuối gồm mở app khi Android offline, bắt đầu phiên mới, xác thực, quét, nhập một profile thử, nhận kết quả và xác minh ESP32 online. Ca này phụ thuộc khắc phục quét, mạng được phép và quy trình phục hồi. Cập nhật cấu hình qua BLE bằng SSID nhập tay có thể thực hiện độc lập với scan khi đã được phép chuyển mạng. [Nguồn](../phase-9/SMART_CONNECTIVITY_FINAL_REPORT.md)

## Phát hành An Tâm 1.3.1

Phiên BLE hiển thị từng bước và có phản hồi khi kết nối kết thúc. Kiểm thử giao diện cục bộ dùng bridge giả lập, mốc BLE thiết bị thật kế thừa ở đoạn trên. Nghiệm thu toàn trình offline ở 1.3.1 PASS_REAL. Điện thoại offline mở BLE, quét 3/3, chủ xác nhận ESP32 vào A và lưu hồ sơ. Sau đó EMQX thấy một phiên và Supabase có thêm mẫu, trong khi B đang tắt..
