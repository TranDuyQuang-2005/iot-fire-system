# An Tâm Phase 11 — checkpoint phát hành

## 1. Tiến độ

| Phase | Kế thừa | Công việc mới | Kết quả | Việc mở |
|---|---|---|---|---|
| 11A | Web năm biểu đồ, Android nhiệt độ 24 giờ | Native safe area, năm series, APK 1.3.2 | PASS_REAL và BUILD_PASS | Hai nhánh UI nhỏ trong [biên bản](ANDROID_CHARTS_ACCEPTANCE.md) |
| 11B | WebSocket 101 có sequence, telemetry hai ứng dụng | Sửa tác vụ và đọc lịch sử cửa sổ 48 giờ gốc | WINDOW_ANALYZED · INCONCLUSIVE | 237 mẫu ở đầu; đuôi 47 giờ 16 phút không có record |
| 11C | Scan 3/3 online và 3/3 offline, BLE, SoftAP, FCM và fallback | Rà soát timeout 39, tách số đo backend và Wi-Fi | PASS_OWNER_CONFIRMED cho fallback | Tự bật SoftAP, recovery vật lý |
| 11D | Bằng chứng host và HW-04 chủ xác nhận | Đối chiếu điều kiện bench và giới hạn | HW-04 PASS_OWNER_CONFIRMED | HW-01–03, HW-05–06; thời gian HW-04 |
| 11E | Bằng chứng từ Phase 0–10 | Ma trận, đối chiếu tài liệu gốc, kiểm tra metadata cohort | Tổng hợp và protocol hoàn tất | Chưa có tập kiểm định độc lập mới |
| 11F | Hai bản thảo, 23 slide, poster và storyboard | Bổ sung VI/EN, cập nhật deck/A1, hồ sơ dự thi và phản biện | Sẵn sàng trình diễn theo kịch bản | Cần footage thật và thể lệ để chốt riêng |

## 2. Ổn định production

| Chỉ số | Kết quả | Phạm vi | Bằng chứng |
|---|---|---|---|
| MQTT/TLS | 1 phiên qua TLS tại lúc probe | 21:35 UTC 29/12/2026 | Observation window |
| Worker và Hosting | HTTP 200 tại lúc probe | 21:35 UTC 29/12/2026 | Observation window |
| Record đã lưu, gap, jitter | 237 mẫu; P50/P95/max 10.090/12.058/15.459 ms; jitter P95 1.968 ms | Chỉ khoảng giữa các bản ghi | [CSV](PRODUCTION_STABILITY_METRICS.csv) |
| Kết nối và biên thiếu mẫu | 1 OFFLINE, 0 ONLINE. Đuôi thiếu 47 giờ 16 phút 40,788 giây | Độ trễ hồi phục và nguyên nhân chưa xác định | [Phân tích](PRODUCTION_STABILITY_48H_ADDENDUM.md) |
| Wi-Fi/MQTT phục hồi | Chủ xác nhận, độ trễ chưa đo | Ca đã làm ở Phase 10 | NETWORK_RECOVERY_FINAL_REPORT.md |
| Cửa sổ đã chọn | 48 giờ, từ 04:35:40 ngày 30/12/2026 đến 04:35:40 ngày 01/01/2027 giờ Việt Nam | Cửa sổ gốc, không gia hạn | [Báo cáo](PRODUCTION_STABILITY_REPORT.md) |

## 3. Phiên bản

| Thành phần | Cũ | Hiện tại | Commit hoặc bằng chứng | Triển khai |
|---|---|---|---|---|
| Android | 1.3.1 / 7 | 1.3.2 / 8 | 9a36960 | APK production đã ký và cài ADB có phép |
| Firebase Hosting | main-Q4UV3CQ7.js | main-Q4UV3CQ7.js | Build/asset Phase 10 | Bản live đã xác minh HTTP và SHA |
| ESP32 | af01c21 | af01c21 | Phase 10 COM7 readback | Firmware hiện hành |
| Worker | Phase 10 | Phase 10 | Baseline HTTP 200 | Worker hiện hành |
| Supabase | Schema Phase 10 | Schema Phase 10 | Truy vấn chỉ đọc | Schema hiện hành |
| GitHub | 62c6f1d | Xem evidence/github-sync.json | Hash remote và local | Fast-forward sau kiểm tra |

## 4. Ba hướng nghiên cứu

| Hướng | Đóng góp đề xuất | Kết quả | Bằng chứng Phase 11 | Giới hạn |
|---|---|---|---|---|
| Digital Twin | Chạy logic C++ firmware thật trên host | 73/73 frame, cutoff 30.000 ms trên đồng hồ ảo | Tổng hợp coverage, bảng đối chiếu | Cần đo pin/relay/timing trên bench |
| IoT chịu lỗi | Đánh giá ACK, idempotency, freshness và khả năng dùng AI cùng nhau | 27/33 → 33/33 unique ở một fixture | Phân tích đối chứng và đo khoảng record production | FIFO hữu hạn; fixture không đo độ bền toàn bộ |
| Hybrid advisory | Cổng chất lượng, UNKNOWN và phân tách điều khiển | F1 0,889 ở bảy lượt đã mở, 7/7 UNKNOWN trong lượt mất dữ liệu kéo dài | Tổng hợp ablation và lựa chọn nguồn kiểm định | Chưa có cohort độc lập mới |

## 5. Việc còn lại

| Hạng mục | Trạng thái | Nguyên nhân | Điều kiện |
|---|---|---|---|
| Kết luận ổn định liên tục 48 giờ | INCONCLUSIVE | Thiếu 47 giờ 16 phút dữ liệu ở đuôi | Cần bằng chứng độc lập về nguyên nhân nếu có |
| Auto SoftAP | BLOCKED | Không kiểm soát được mọi AP đã lưu | Môi trường riêng được phép và kế hoạch phục hồi |
| HW-01–03, HW-05–06 | BLOCKED | Chưa xác minh cụ thể bàn thử/thiết bị đo | Điều kiện theo HARDWARE_ACCEPTANCE_FINAL.md |
| HW-04 latency | Chưa đo | Chưa có mốc kết nối đồng bộ | Bench và capture thích hợp |
| AI độc lập | BLOCKED | Chưa xác minh cohort đủ chuẩn | Fire/nuisance, run độc lập, protocol và license |
| Video và hồ sơ theo thể lệ | Chờ đầu vào | Chưa có footage hoặc thể lệ cụ thể | Kịch bản quay và khung hồ sơ đã có |
