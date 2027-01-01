# Điều kiện còn thiếu

| Hạng mục | Trạng thái | Điều kiện chốt |
|---|---|---|
| Độ ổn định production trong 48 giờ | INCONCLUSIVE | Đã chốt cửa sổ gốc. Thiếu bản ghi ở đuôi 47 giờ 16 phút 40,788 giây, không có cặp OFFLINE→ONLINE và không xác định nguyên nhân gián đoạn. [Báo cáo](PRODUCTION_STABILITY_REPORT.md) |
| Tự kích hoạt SoftAP | BLOCKED | Cửa sổ bảo trì có quyền kiểm soát mọi AP của một tập hồ sơ thử an toàn; A hiện không quản trị được |
| HW-01 | BLOCKED | Tín hiệu kích an toàn có mốc chuẩn và logic analyzer/oscilloscope để đo chân |
| HW-02/03 | BLOCKED | Cách ly độc lập cả ba tải đã xác minh tại bàn thử, thiết bị đo nhiều kênh và mốc reset/cutoff |
| HW-04 định lượng | BLOCKED | Mốc mất Wi-Fi, DHCP, MQTT và telemetry đồng bộ; kết quả chủ xác nhận vẫn đạt |
| HW-05 | BLOCKED | Điều kiện mất nguồn có kiểm soát với tải cách ly và đối chiếu event ID/ACK/backend |
| HW-06 | BLOCKED | Môi trường NVS được phép gây áp lực, giữ profile production và đo write/commit/erase |
| Đánh giá AI độc lập | BLOCKED | Cohort chưa mở, fire/nuisance tin cậy, run độc lập, cảm biến/unit/protocol/license có thể đối chiếu |
| Hồ sơ theo thể lệ và video hoàn chỉnh | Chờ đầu vào | Tên/thể lệ cuộc thi và footage thực, dùng storyboard đã cập nhật |
| Tooltip chạm canvas và offline UI toàn phần | Chưa xác minh trực tiếp | Tái hiện có mục tiêu trên Android nếu cần chốt riêng hai nhánh |
