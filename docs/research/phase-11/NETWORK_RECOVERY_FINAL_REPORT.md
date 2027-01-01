# Nghiệm thu kết nối và phục hồi dữ liệu

| Ca | Trạng thái | Bằng chứng hiện hành |
|---|---|---|
| Wi-Fi Scan | INHERITED_PASS | 3/3 online và 3/3 khi điện thoại offline trên af01c21 |
| BLE offline | INHERITED_PASS | Nhập A qua BLE, xác nhận lưu rồi đối chiếu EMQX và Supabase |
| SoftAP có phiên | INHERITED_PASS | Lượt thứ hai chọn A thành công, MQTT và telemetry hồi phục |
| Lựa chọn mạng | INHERITED_PASS | Chủ xác nhận A ưu tiên 9, B dự phòng 4 |
| Tự chuyển và MQTT reconnect | PASS_OWNER_CONFIRMED | Chủ tự thử, giữ nguyên hồ sơ |
| Tắt AP A có kiểm soát | BLOCKED | Chủ không có quyền quản trị A |
| Tự mở SoftAP khi tất cả AP mất | BLOCKED | Chưa có môi trường riêng được phép kiểm soát với hồ sơ an toàn |
| Recovery latency Wi-Fi và jitter chuyển mạng | Chưa đo | Cần mốc mất sóng, association/DHCP, EMQX connect và mốc mẫu mới trong cùng cửa sổ có đồng hồ đồng bộ |

Log lần SoftAP đầu có reason 39 **WIFI_REASON_TIMEOUT**, association_event=0 và ip_event=0. Điểm dừng quan sát là trước association/IP, chưa đủ phân biệt lỗi xác thực, xung đột AP+STA hay nguyên nhân môi trường. Portal còn hoạt động để trả trạng thái lỗi. Firmware phục hồi profile đã lưu và MQTT; lượt hai thành công. Nhận định Phase 11 giữ sự cố là một lần timeout, chưa tái hiện → chưa có căn cứ sửa firmware. [Báo cáo Phase 10](../phase-10/SOFTAP_FINAL_ACCEPTANCE.md) · [Mã lý do Espressif](https://docs.espressif.com/projects/esp-idf/en/v4.4.5/esp32/api-guides/wifi.html)

Phase 11B có một OFFLINE và không có ONLINE kế tiếp trong cửa sổ gốc. Vì vậy chưa tính được thời gian OFFLINE→ONLINE từ backend. Các mốc association, DHCP và MQTT chưa có phép đo riêng. [Quan sát 48 giờ](PRODUCTION_STABILITY_REPORT.md)
