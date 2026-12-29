# Kiểm chứng giao nhận chịu lỗi

| Kịch bản ghép | So sánh | Kết quả | Giới hạn |
|---|---|---|---|
| Mất MQTT, Phase 3 | Send-once và outbox idempotent | Commit unique 27/33 → 33/33. P95 độ trễ 1 → 23,4 tick | Tick fixture, không đổi sang mili giây production |
| Mất ACK, Phase 3 | Send-once, retry có/không dedup | ACK 21/33 → 33/33. Retry thiếu dedup tạo 15 ghi trùng, idempotent 0 | ACK và commit là hai mốc |
| EN54 lỗi phối hợp, Phase 4 | Send-once và durable FIFO | Đến hạn 1.620/2.420 → 2.000/2.420, F1 V5 0,522 → 0,750 | Cùng workload fixture |
| FR4019 mất RH và outage 31 s, Phase 5 | Send-once và FIFO | Đến hạn 672/968 → 816/968, F1 đều 0 | Phục hồi gói chưa đủ phục hồi kênh thiếu |
| Mendeley outage 60 s, Phase 8 | Send-once và FIFO | Commit đến hạn 295 → 316. Cả hai có 0 frame live hợp lệ và UNKNOWN 7/7 | Backfill không làm tín hiệu tươi |
| 32 slot, Phase 5 | FIFO, static reserve, adaptive reserve | Commit 51, 45, 45 trên 100 event. Static giảm mất critical 4 → 0 và tăng tổng mất 49 → 55 | Không đủ căn cứ thay chính sách production |

NVS giữ logical ID và queue sự kiện qua boot theo bằng chứng host. App ACK sau DB commit, retry có giới hạn, dedup theo ID. Watermark phía Worker chặn frame cũ hoặc trùng theo boot và sequence. Telemetry thường dùng hàng đợi ghi đè một phần tử và được Worker lưu có điều kiện. Số lượng record lịch sử vì vậy không đại diện tổng gói MQTT.

Production Phase 11 chỉ quan sát telemetry và sự kiện kết nối hiện có. Báo cáo 48 giờ phân biệt khoảng record, tín hiệu OFFLINE→ONLINE ở backend và độ trễ Wi-Fi/MQTT chưa đo. [Benchmark kế thừa](../phase-10/FAULT_TOLERANCE_FINAL_EVALUATION.md) · [Ổn định Phase 11](PRODUCTION_STABILITY_REPORT.md)
