# Phase 11B — Quan sát production trong cửa sổ 48 giờ

**Đã phân tích xong cửa sổ gốc. Dữ liệu không đủ để kết luận ổn định liên tục 48 giờ.** Lịch sử Supabase có 237 mẫu ở đầu cửa sổ và không có bản ghi trong 47 giờ 16 phút 40,788 giây sau mẫu cuối.

| Mốc | Giờ Việt Nam (UTC+7) | UTC |
|---|---|---|
| Mở cửa sổ, bao gồm | 30/12/2026 04:35:40 | 2026-12-29 21:35:40 |
| Mẫu đầu | 30/12/2026 04:35:50,890 | 2026-12-29 21:35:50.890 |
| Mẫu cuối | 30/12/2026 05:18:59,212 | 2026-12-29 22:18:59.212 |
| DEVICE_OFFLINE | 30/12/2026 05:19:14,403 | 2026-12-29 22:19:14.403 |
| Đóng cửa sổ, loại trừ | 01/01/2027 04:35:40 | 2026-12-31 21:35:40 |

## Kết quả và phạm vi

| Chỉ số | Kết quả | Phạm vi |
|---|---|---|
| Bản ghi đã lưu | 237 | Một ESP32. Đối chiếu với tổng chính xác của PostgREST |
| P50 / P95 / max khoảng giữa mẫu | 10.090 / 12.058 / 15.459 ms | 236 khoảng giữa bản ghi, tách riêng hai biên cửa sổ |
| Jitter P95 của khoảng giữa mẫu | 1.968 ms | Độ lệch tuyệt đối khỏi median 10.090 ms của 236 khoảng dương tối đa 25 giây |
| Khoảng nội bộ vượt 25 giây | 0 | Chỉ tính giữa hai bản ghi có mặt |
| Biên đầu / đuôi thiếu dữ liệu | 10,890 giây / 47 giờ 16 phút 40,788 giây | Đọc riêng hai biên. Truy vấn HEAD độc lập xác nhận 0 bản ghi ở đuôi |
| Số ô một giờ có mẫu / không mẫu | 1 / 47 | 48 ô liên tiếp căn theo giờ mở cửa sổ |
| DEVICE_OFFLINE / DEVICE_ONLINE | 1 / 0 | Điểm nhìn backend. Một OFFLINE không có ONLINE kế tiếp trong cửa sổ |
| Độ trễ phục hồi backend | Chưa đo được | Không có cặp OFFLINE→ONLINE hoàn chỉnh |
| Timestamp trùng / ID trùng / timestamp lỗi | 0 / 0 / 0 | Bản ghi Supabase đã chấp nhận. ID ở đây là khóa bản ghi |
| Uptime giảm / giá trị thiếu hoặc không hợp lệ | 1 / 0 | Giảm từ 533.514 xuống 8.059 ms, sau đó tăng tiếp |
| Wi-Fi association, DHCP, MQTT reconnect và tỷ lệ mất gói | Chưa đo | Thiếu mốc từng chặng và mẫu số gói kỳ vọng |

Sự kiện OFFLINE được ghi 15,191 giây sau mẫu đã lưu cuối, phù hợp về cỡ thời gian với cấu hình backend 15 giây. Worker xác định offline từ thời điểm nhận telemetry gần nhất, trong khi Supabase chỉ lưu có điều kiện. Sự kiện này hỗ trợ kết luận backend ngừng thấy thiết bị trong cửa sổ. Chưa đủ bằng chứng để quy nguyên nhân cho mất điện, Wi-Fi, broker hay một dịch vụ cụ thể. [CSV số liệu](PRODUCTION_STABILITY_METRICS.csv) · [Phân tích uptime và sự cố tác vụ](PRODUCTION_STABILITY_48H_ADDENDUM.md) · [Logic offline](../../../cloudflare/worker/src/realtime.ts)

## Phương pháp

Tác vụ Windows đã sửa chạy thành công lúc 22:22:07 ngày 01/01/2027 giờ Việt Nam. Công cụ [observe_stability.mjs](../../../tools/research/phase11/observe_stability.mjs) dùng các yêu cầu GET cho một thiết bị, lọc UTC `[bắt đầu, kết thúc)`, đọc `SensorReadings` và sự kiện kết nối từ `Events`, phân trang theo ID tăng và kiểm tổng chính xác. Lượt đối chiếu riêng kiểm tra thiết bị duy nhất, toàn bộ nhóm sự kiện và đuôi thiếu mẫu bằng GET/HEAD trong cùng biên. Benchmark và cửa sổ quan sát cũ không được chạy lại hoặc kéo dài.

Firmware publish mục tiêu 2 giây. Worker lưu telemetry thường có điều kiện khoảng 10 giây, với đường riêng cho trạng thái nghiêm trọng hoặc chuyển trạng thái. Khoảng giữa record và jitter đo biến động dữ liệu đã lưu. Bảng `SensorReadings` không lưu lịch sử boot ID, sequence, watermark hoặc lý do reset nên không thể quy 1 lần giảm uptime cho watchdog. [Firmware telemetry](../../../firmware/src/main.cpp) · [Schema ghi đo](../../../cloudflare/worker/src/data.ts)

Khi mở cửa sổ ở Phase 11, probe riêng thấy 1 phiên EMQX qua TLS, Worker và Hosting HTTP 200 và mẫu mới ở Supabase. Build `af01c21` và WebSocket 101, sequence 454–461 thuộc bằng chứng Phase 10. Các mốc này mô tả từng lần kiểm tra. [Bằng chứng Phase 10](../phase-10/PRODUCTION_END_TO_END_REPORT.md)
