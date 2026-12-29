# Kiến trúc chịu lỗi

| Workload ghép | Gửi một lần | Bền vững hoặc dedup | Ý nghĩa |
|---|---:|---:|---|
| Phase 3, mất MQTT | 27/33 unique | 33/33 unique với durable-idempotent | Giảm mất khi mạng hồi, tăng độ trễ P95 từ 1 lên 23,4 tick |
| Phase 3, mất ACK | 21/33 ACK | 33/33 ACK; retry thiếu dedupe tạo 15 ghi trùng, idempotent tạo 0 | Commit và ACK là hai mốc riêng |
| Phase 4, EN54 lỗi phối hợp | 1.620/2.420 tới hạn, F1 V5 0,522 | FIFO 2.000/2.420, F1 0,750 | Có lợi trong fixture này |
| Phase 5, FR4019 mất RH và outage 31 s | 672/968 tới hạn | FIFO 816/968 tới hạn; cả hai F1 0 | Phục hồi packet không phục hồi modality |
| Phase 8, Mendeley outage 60 s | 295 commit tới hạn | FIFO 316 commit tới hạn, cả hai 0 frame mới hợp lệ và 7/7 UNKNOWN | History và live endpoint cần freshness riêng |

Ở 32 slot, Phase 5 static reserve giảm mất critical 4 xuống 0 và tăng tổng số mất 49 lên 55. Phase 0C kiểm atomic journal, recovery boot và ACK theo logical ID ở host. Backend loopback/PostgreSQL kiểm watermark qua restart, reject boot cũ, dedup và trạng thái command terminal. Phase 1A mô phỏng 1/5/20/100 thiết bị, Phase 1B staging có 1.512 telemetry và 252 event unique, chặn 8 duplicate chủ động. Ở production Phase 9 thấy broker session và telemetry bổ sung. Chưa quan sát một event tự nhiên đủ evidence ACK trong cửa sổ mới.

ACK ở tầng ứng dụng chỉ sau commit thành công. Watermark quyết định frame còn đủ mới để hiển thị live. Mạng reconnect và retry giúp hoàn tất event queue, trong khi telemetry production hiện dùng queue một phần tử ghi đè. [Bảng metrics](../phase-9/RELIABILITY_BENCHMARK_MASTER.csv) · [F16](../../audit/phase-0c/F16_PERSISTENT_WATERMARK_REPORT.md)

## So sánh chính sách trong cùng kịch bản

Ở mất mạng dài 32 slot, FIFO có 51 commit, giữ chỗ tĩnh có 45 và giữ chỗ thích nghi có 45 trên 100 event. Giữ chỗ thay đổi ưu tiên nhận vào và đánh đổi mất tổng với mất nghiêm trọng. Baseline gửi một lần thuộc các thí nghiệm transport ghép riêng. Giới hạn commit, ACK, giao tới hạn và freshness cần được trình bày đồng thời. [Bảng Pareto](../phase-5/QUEUE_POLICY_PARETO_ANALYSIS.csv)
