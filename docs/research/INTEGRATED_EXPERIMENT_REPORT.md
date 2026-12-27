# Thực nghiệm tích hợp Phase 3

Ba phép thử liên kết theo câu hỏi nghiên cứu. Đối chứng transport đo mất dữ liệu và ACK theo workload. Cùng loại lỗi ở cấp chuỗi NIST đo F1 và coverage trên các lượt ghép. Một trace Twin dùng nhiệt/ẩm đưa qua Isolation Forest học từ 65% đầu lịch sử An Tâm, đặt cutoff bằng p95 trên 35% sau, và hiển thị tư vấn cạnh quan sát V3.

- Pha NIST có 35 so sánh ghép ở 120 giây. RF giảm từ F1 0,762 xuống 0,700 khi mất chuỗi và 0,400 khi lỗi kết hợp. Gate kết hợp từ chối toàn bộ lượt khi lỗi phối hợp.
- 14/14 frame Twin giữ cùng trạng thái và ba cờ ngõ ra. Cửa sổ DHT lỗi được đánh dấu UNAVAILABLE. Việc đo này kiểm tra ranh giới advisory, chưa đánh giá thuật toán phát hiện trên phần cứng.
- Durability tăng số lượt dữ liệu nhận đủ trong mô phỏng một số lỗi. Các benchmark dùng đơn vị khác nhau, chưa đo được mức F1 tăng nhờ transport với một chuỗi ESP32 đã gán nhãn end-to-end.
- Chi phí hiện có gồm latency/CPU/allocation của các module riêng. Độ trễ, CPU và RAM toàn pipeline production chưa được đo.

Bằng chứng nằm ở `evidence/integrated/`, gồm hai biểu đồ, bảng so sánh và trace advisory.
