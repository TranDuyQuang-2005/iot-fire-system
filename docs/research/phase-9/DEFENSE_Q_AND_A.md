# Câu hỏi phản biện

**Tại sao nghiên cứu không ưu tiên F1 cao nhất?** F1 phụ thuộc cohort, deadline và số ca chấm được. FR4019 giữ coverage nhưng bỏ sót cả bốn fire khi lỗi phối hợp. Kết quả âm này giúp định nghĩa policy abstention và ngưỡng readiness.

**Mendeley F1 cao có chứng minh An Tâm phát hiện cháy?** Nó mô tả 7 lượt giữ riêng từ một phòng. An Tâm thiếu CO/PM/UV tương ứng và ground truth cháy độc lập. Phase 8 dùng lại nhóm đã mở cho thăm dò.

**MQ‑2 toàn 4095 có hỏng không?** 4095 là mã cực đại. Có ba mẫu ngoài rail trong một lượt gas xác nhận. Cần đo đường AO và đối chiếu DO hoặc chuẩn đo để phân biệt saturation với stuck.

**AI có thể điều khiển bơm không?** Đường firmware V3 xử lý GPIO, cutoff và RESET. Advisory được giữ sidecar. Các fixture host kiểm hash trace bất biến.

**Tại sao durable FIFO không giúp tăng recall mọi lúc?** ACK và giữ packet không bảo đảm age hoặc modality. Trong outage dài, commit lịch sử tăng nhưng deadline vẫn không có frame đủ mới.

**Có kiểm cháy thật, alarm latencies và physical parity chưa?** Bằng chứng hiện có là lab đã công bố, một thiết bị normal/hot thụ động và host với output ảo. Chưa có phép đo onset vật lý hoặc relay/reset hiện thời.
