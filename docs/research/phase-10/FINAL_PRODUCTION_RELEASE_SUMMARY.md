# An Tâm 1.3.1 – Kết quả phát hành

## 1. Lỗi sản phẩm

| Lỗi | Nguyên nhân xác định | Cách sửa | Trước sửa | Sau sửa | Trạng thái |
|---|---|---|---|---|---|
| Wi-Fi Scan | Source cũ có thể khởi động scan khi STA đang kết nối | Lập lịch theo trạng thái STA, giữ thông tin vòng đời scan | 0/3 online, 0/1 offline | 22f0d54: online 0/3; lượt chẩn đoán trả -2 sau 2.412 ms. af01c21: online 3/3 và Android offline 3/3. Log COM7 online ghi 3.399, 3.402 và 3.399 ms, mỗi lượt lọc 12 mạng và sự kiện SDK status 0. | PASS_REAL |
| Mạng A và B | Priority cũ bị recency lấn. Nguyên nhân A không vào mạng còn mở | Priority trước, recency phá hoà, fallback giữ hồ sơ | B đang phục vụ | A đang phục vụ production. Hotspot B giữ cấu hình 2,4 GHz, Windows đã tắt riêng bộ hẹn giờ tự ngắt khi không có máy khách để B sẵn sàng dự phòng. | Chờ nghiệm thu mạng A |
| Portal SoftAP | Phản hồi chậm khi chờ HTTP và STA | Báo ngay trước HTTP, kiểm dữ liệu và đọc kết quả Wi-Fi/MQTT | Chủ báo bấm lưu không thấy phản hồi | Kiểm thử portal cục bộ đạt, toàn trình PASS_REAL ở lượt 2. Portal xác thực OLED, chủ chọn A từ danh sách và xác nhận thông báo đã kết nối Wi-Fi và lưu. COM7 ghi MQTT Connected, EMQX thấy một phiên và Supabase có thêm mẫu. Lượt 1 timeout Wi-Fi 39 trước association/IP, rồi tự quay về hồ sơ đã lưu. | PASS_REAL |
| Tab Biểu đồ | Hai yêu cầu history ban đầu, thiếu tự tải lại khi quay lại sau lỗi. Ca trống cụ thể chưa tái hiện | Quản lý vòng đời canvas, retry, một yêu cầu và giữ dữ liệu gần nhất | Hai yêu cầu history lúc khởi động có SignalR | Một yêu cầu, năm biểu đồ trên Web live, chủ thấy biểu đồ Android | PASS_REAL |

## 2. Nâng cấp giao diện

| Màn hình | Vấn đề cũ | Cải thiện | Before/After | Nghiệm thu |
|---|---|---|---|---|
| Wi-Fi và OLED | Ít ngữ cảnh và thiếu hướng dẫn mã hai dòng | Ba bước, xác thực 24 ký tự, mã ẩn, hỗ trợ ngôn ngữ và trạng thái phiên | wifi-oled-*.png | PASS_STAGING |
| Danh sách Wi-Fi | Khó phân biệt đã lưu, ưu tiên và hiện dùng | Tách danh sách quét và hồ sơ, hiện SSID, dBm, bảo mật và tiến trình khi có dữ liệu | wifi-networks-after-*.png | PASS_STAGING |
| Portal | Nút lưu thiếu phản hồi tức thời | Trạng thái ngay cạnh nút, mật khẩu có hiện/ẩn, giao diện co giãn | portal-*.png | PASS_STAGING |
| Thông báo | Nội dung toast kém nổi bật | Viền theo mức độ, chữ foreground, nút đóng và nhãn mức độ | NOTIFICATION_UI_ACCEPTANCE.md | Kiểm UI, kế thừa I07 PASS_OWNER_CONFIRMED |
| Biểu đồ | Cần cải thiện trạng thái tải và thông tin mẫu | Khoảng trống tín hiệu, số mẫu, trung bình và thời điểm mẫu cuối | charts-desktop-*.png và charts-mobile-after.png | Web live và Android xác nhận hiển thị |

## 3. Biểu đồ

| Biểu đồ | Nguồn dữ liệu | Lỗi ban đầu | Web | Android |
|---|---|---|---|---|
| Nhiệt độ °C | SensorReadings của ESP32_001 | Lỗi tab, phạm vi xác định tại báo cáo Charts | Có dữ liệu live đã xác thực | Ảnh Android xác nhận đường nhiệt độ và bộ lọc 24 giờ. |
| Độ ẩm % | SensorReadings của ESP32_001 | Lỗi tab, phạm vi xác định tại báo cáo Charts | Có dữ liệu live đã xác thực | Có trong bộ chọn. Chưa có bằng chứng riêng trên điện thoại. |
| MQ-2 AO theo ADC | SensorReadings của ESP32_001 | Lỗi tab, phạm vi xác định tại báo cáo Charts | Có dữ liệu live đã xác thực | Có trong bộ chọn. Chưa có bằng chứng riêng trên điện thoại. |
| Flame theo trạng thái ghi nhận | SensorReadings của ESP32_001 | Lỗi tab, phạm vi xác định tại báo cáo Charts | Có dữ liệu live đã xác thực | Có trong bộ chọn. Chưa có bằng chứng riêng trên điện thoại. |
| Tốc độ nhiệt °C/s | SensorReadings của ESP32_001 | Lỗi tab, phạm vi xác định tại báo cáo Charts | Có dữ liệu live đã xác thực | Ảnh Android xác nhận đường xu hướng nhiệt. |

Bộ lọc và tra mẫu bằng bàn phím đã qua kiểm staging, lịch sử dùng dữ liệu thật. Mẫu đang hiển thị quyết định phạm vi thống kê.

## 4. Release

| Thành phần | Bản cũ | Bản mới | Commit | Production |
|---|---|---|---|---|
| ESP32 production | Image đang chạy trước phát hành | af01c21 | af01c2100f8dc92579109fdedf0a9caaa47eb5c1 | FLASH_VERIFIED; runtime af01c21 |
| Android | 1.3.0, versionCode 6 | 1.3.1, versionCode 7 | 74cd730993fc54e12352adb98cbe605f93cc3da5 | Chữ ký khớp, ADB thấy bản đang cài |
| Web | main-XRZEWNOC.js | main-Q4UV3CQ7.js | 74cd730993fc54e12352adb98cbe605f93cc3da5 | PASS_PRODUCTION |
| GitHub main | 7e3e2266e9249cc0d70c952b5a7e061569b52c53 | 7e3e2266e9249cc0d70c952b5a7e061569b52c53 | 7e3e2266e9249cc0d70c952b5a7e061569b52c53 | Đủ điều kiện đồng bộ theo chủ dự án; xem evidence/github-sync.json |

Rule Baseline V3 bảo toàn theo đối chiếu diff. I07/FCM tiếp tục PASS_OWNER_CONFIRMED. Firmware BIN và ELF lưu trong kho cục bộ riêng. APK và SHA-256 kèm hồ sơ. Nếu cần quay lui Android, phát hành mã nguồn tương ứng với versionCode cao hơn bằng cùng chứng thư.

## 5. Việc còn lại

| Hạng mục | Trạng thái | Điều kiện thiếu | Bước tiếp theo |
|---|---|---|---|
| Multi-WiFi A → B → A | BLOCKED | Chủ dự án không có quyền làm AP A ngừng phát; giữ nguyên mạng A và B. | Theo dõi kết nối dài hạn |
| HW-01–06 | BLOCKED | Cần bàn thử, thiết bị đo và điều kiện an toàn | Đo các HW còn thiếu |

HW-03 đã có xác nhận cách ly từ chủ dự án. Các phép đo vật lý theo HW-01 đến HW-06 được theo dõi trong HARDWARE_ACCEPTANCE_REPORT.md.
