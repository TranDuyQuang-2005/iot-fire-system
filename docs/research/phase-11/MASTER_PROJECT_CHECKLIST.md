# Checklist tổng thể Phase 11

| ID | Trạng thái | Điều kiện hoặc bằng chứng |
|---|---|---|
| A1, A3 | PASS_REAL | Cuộn, thanh hệ thống, bàn phím OLED, dialog, tab và theme |
| A2 | PASS_REAL | Năm series và thao tác thời gian/phân trang/cursor trên Android; test cục bộ lỗi tải/empty. Offline riêng và tap tooltip vật lý chưa xác minh |
| A4 | BUILD_PASS | APK 1.3.2 / 8 ký production, đã cài đúng bản qua ADB |
| B1 | PASS_PRODUCTION | Probe mới MQTT/TLS, Worker, Hosting, Supabase, Android. WS xác thực và sequence kế thừa Phase 10 |
| B2–B4 | WINDOW_ANALYZED · INCONCLUSIVE | Tác vụ đã sửa và thoát 0. Cửa sổ gốc có 237 mẫu, thiếu phần đuôi 47 giờ 16 phút. [Báo cáo](PRODUCTION_STABILITY_REPORT.md) |
| C1 | INHERITED_PASS | Scan 3/3 online và offline, BLE offline, SoftAP lưu mạng, MQTT recovery |
| C2 | BLOCKED | Chưa có đủ điều kiện làm mọi AP đã lưu cùng mất sóng |
| C3 | INHERITED_PASS | Timeout 39 trước association/IP; lượt hai đã lưu A và phục hồi |
| C4 | PASS_OWNER_CONFIRMED cho hành vi | Jitter giữa record 1.968 ms. Một OFFLINE, không có ONLINE để ghép. Latency Wi-Fi/MQTT chưa đo |
| C5 | NOT_APPLICABLE | Không có thay đổi firmware |
| D04 | PASS_OWNER_CONFIRMED | Chủ tự thử chuyển mạng và MQTT phục hồi. Chưa đo thời gian |
| D01–03, D05–06 | BLOCKED | Chờ xác minh bàn thử và thiết bị đo |
| E1–E4, E6 | FIXED_LOCAL | Evidence matrix, tổng hợp đúng mẫu số, đối chiếu nguồn gốc và giới hạn |
| E5 | BLOCKED | Chưa có cohort độc lập đủ tiêu chí |
| F1, F2, F4 | FIXED_LOCAL | 23 slide, A1, bổ sung VI/EN, hồ sơ tổng quát và phản biện |
| F3 | FIXED_LOCAL | Kịch bản/quay dựng 1/3/5 phút sẵn sàng. Footage video thực tế còn thiếu |
| Rule V3, I07/FCM | INHERITED_PASS | Phạm vi patch giao diện Android và observer read-only |
