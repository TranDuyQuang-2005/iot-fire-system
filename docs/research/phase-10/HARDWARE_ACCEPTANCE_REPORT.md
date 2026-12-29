# Nghiệm thu phần cứng HW-01–06

| ID | Đã có | Điều kiện còn thiếu |
|---|---|---|
| HW-01 | Replay/host xác nhận luồng xử lý Flame | Tín hiệu đầu vào đã kiểm soát và đo thời gian ở cảm biến cùng firmware trên bàn thử. |
| HW-02 | Cutoff 30.000 ms theo clock ảo và cờ output quan sát được | GPIO, tiếp điểm relay và cutoff vật lý bằng thiết bị đo dưới điều kiện tải phù hợp. |
| HW-03 | COM7 và lịch sử bàn thử staging | Xác minh điện đầu ra của bơm, quạt, còi từ reset qua ROM và boot. Cần khóa/cách ly tải được xác nhận. |
| HW-04 | Mất kết nối và MQTT/Supabase phục hồi trên thiết bị thật ở Phase 9 | Tận dụng lượt chuyển mạng Phase 10 khi có. Còn jitter, phân bố recovery latency và theo dõi dài hơn. |
| HW-05 | Durable outbox, ID, ACK và dedup trên host | Mất nguồn thật trong điều kiện an toàn với event chưa ACK và đối chiếu backend. |
| HW-06 | Benchmark queue và NVS host | Đo thời gian ghi/commit/erase NVS và áp lực journal/staging trên phần cứng với tải cách ly. |

Giữ FIFO production theo checklist F05. COM7 giữ đóng trong phiên thụ động. [Bàn thử Phase 9](../phase-9/HARDWARE_ACCEPTANCE_REPORT.md) · [An toàn reset](../../smart-connectivity-release/HARDWARE_SAFETY_VERIFICATION.md)

## Phát hành An Tâm 1.3.1

HW-03 có xác nhận thao tác với ba tải được cách ly độc lập. Có log sao lưu và readback app0 COM7. Phép đo điện hoặc tiếp điểm qua reset, ROM và boot còn thiếu. Sau boot, telemetry hiển thị NORMAL/AUTO và cả ba cờ tải OFF; bản ghi trước phát hành ở MANUAL. HW-01 cần đo Flame, HW-02 cutoff bơm vật lý, HW-04 đã PASS_OWNER_CONFIRMED cho chuyển mạng tự động và khôi phục MQTT. Độ trễ phục hồi, jitter và phép thử tắt AP A có đo còn thiếu, HW-05 thử mất nguồn với event chưa ACK, và HW-06 cần đo áp lực và thời gian commit NVS thật.
