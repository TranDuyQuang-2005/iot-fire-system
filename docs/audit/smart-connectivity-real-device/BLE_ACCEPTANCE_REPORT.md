# BLE trên ESP32_001 và Android 1.3.0

Đã kiểm trực tiếp qua Android 15, WebView và plugin Capacitor BLE. ADB khởi chạy giao diện và quét, chủ thiết bị nhập mã OLED trên điện thoại. Kết nối thật được xác nhận bằng các thao tác chỉ xuất hiện sau xác thực và bằng kết quả đọc hồ sơ Wi‑Fi.

| Ca | Kết quả |
| --- | --- |
| Quyền và discovery | Android đã cấp Bluetooth Scan và Connect. Một lượt quét có đo thấy đúng `AnTam-ESP32_001`; quan sát UI đầu tiên sau 7,70 giây. |
| GATT và mở phiên | Mở phiên BLE và hiện lời nhắc OLED. Một lần mở lại được quan sát sau tối đa 3,678 giây tính từ thao tác chạm. Không cần nút vật lý hoặc Serial. |
| Mã OLED | Chủ thiết bị nhập mã trực tiếp. Giao diện mở các thao tác đã xác thực và đọc được hồ sơ. Không thu nội dung mã hoặc thông tin Wi-Fi. |
| Quét Wi-Fi qua GATT | Tái hiện hai lần. App không đưa ra danh sách mạng. Lần đo sau hồi phục hiển thị lỗi sau khoảng 5,75 giây. Trên firmware hiện chạy, tham số active scan là tối đa 90 ms/kênh, thấp hơn 100 ms/kênh tối thiểu do Arduino ESP32 2.0.17 đặt. |
| Kết thúc phiên | App trở về giao diện quét sau khi lưu thành công; qua phiên đọc tiếp theo, thao tác Kết thúc phiên cũng được kiểm. Chính sách hết hạn 5 phút/cooldown 2 phút chưa được đo bằng một phiên kiểm soát riêng. |
| Reconnect | Sau khi phiên đầu đóng, ADB mở lại GATT, chủ thiết bị xác thực và đọc hồ sơ thành công. |
| Android không Internet | Xác minh Android không có default network. Discovery vẫn thấy ESP32_001 sau tối đa 7,50 giây, nhưng phiên GATT ở lượt này báo gián đoạn và không hiện trường nhập mã. Wi-Fi và dữ liệu di động trên Android đã về trạng thái ban đầu. |
| Sai mã thử | Một mã đối chứng không bí mật bị từ chối khi Android online. Thông báo xuất hiện trong 3,266 giây quan sát, giao diện Wi-Fi không mở. |

Đã chỉnh mức tối đa quét thành 120 ms ở cả hai bản nguồn firmware. Đối chiếu giới hạn SDK và hồi quy host đạt. Bo production vẫn chạy image cũ; ca quét giữ **FAIL trên bo hiện tại**, chờ nghiệm thu bản ứng viên. [Arduino ESP32 core 2.0.17](https://github.com/espressif/arduino-esp32/blob/2.0.17/libraries/WiFi/src/WiFiScan.cpp) · [Espressif Wi-Fi API](https://docs.espressif.com/projects/esp-idf/en/latest/esp32/api-reference/network/esp_wifi.html)

Số đo ADB gồm độ trễ đọc UI. Phiên nhập mã OLED do người dùng thao tác trực tiếp nên chưa có thời gian xử lý xác thực tách riêng hoặc tỷ lệ thống kê ngoài các lượt quan sát được.

Crash buffer và Android event log được kiểm bằng lọc package. Trong cửa sổ log lấy mẫu, không thấy bản ghi crash hoặc ANR của An Tâm. Lượt GATT offline gián đoạn được giữ là vấn đề mở; chưa xác định nguyên nhân riêng.
