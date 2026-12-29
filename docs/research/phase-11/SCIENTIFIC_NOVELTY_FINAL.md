# Ba đóng góp khoa học

1. **Digital Twin tái sử dụng logic firmware.** Harness C++ chạy cùng luật điều khiển, thay ngoại vi và clock qua adapter. Kết quả 73/73 frame ở nhóm ca đã định nghĩa và cutoff host 30.000 ms hỗ trợ parity trong fixture. Phạm vi còn thiếu là điện, relay và timing vật lý.
2. **IoT chịu lỗi đo đồng thời commit, freshness và tác động lên AI.** Outbox bền, app ACK, retry, idempotency và watermark nối các mốc tách biệt. Kịch bản mất MQTT cải thiện 27/33 → 33/33 commit; ví dụ FR4019 và Mendeley chỉ ra data delivery phục hồi có thể đi cùng F1 bằng 0 hoặc UNKNOWN.
3. **Hybrid dựa trên chất lượng dữ liệu và ranh giới quyền điều khiển.** Advisory áp dụng điều kiện freshness và lý do UNKNOWN. COMMON_SENSOR F1 0,889 trên bảy lượt Mendeley đã mở. Mất gói dài trả UNKNOWN 7/7. So sánh đối chứng và ca transfer âm được giữ trong hồ sơ.

Đóng góp tích hợp được đề xuất là đánh giá cùng chuỗi từ logic firmware, giao nhận và freshness đến advisory, bên cạnh việc đối chiếu quyền điều khiển tại biên. Literature ghi nhận các ý tưởng riêng lẻ như test firmware với ngoại vi mô hình hóa, vận chuyển có ACK, selective prediction và Simplex. Kết quả đối chiếu giới hạn trong các nguồn đã rà. [Đối chiếu công trình](RELATED_WORK_COMPARISON.md) · [Ma trận claim](SCIENTIFIC_EVIDENCE_MATRIX.csv)
