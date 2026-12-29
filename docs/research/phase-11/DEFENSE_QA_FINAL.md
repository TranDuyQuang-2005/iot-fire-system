# Phản biện Phase 11

| Câu hỏi | Trả lời |
|---|---|
| Điểm mới có nằm ở từng thuật toán? | Phạm vi đóng góp là tích hợp kiểm chứng logic firmware, giao nhận/freshness và advisory có UNKNOWN. Phương pháp và đóng góp đã đối chiếu với P2IM, MQTT, Flink, selective prediction và Simplex. |
| Vì sao Digital Twin? | Tái sử dụng logic C++ giúp replay các mốc state/actuator và kiểm timer trong điều kiện tái lập, kể cả kịch bản rủi ro. Logic 73/73 và cutoff 30.000 ms cần phân biệt với timing relay thật. |
| Durable FIFO mất sự kiện lúc nào? | Mất điện hoặc outage dài có thể vượt số slot. Send-once, FIFO và reserve có các đánh đổi tổng mất, critical loss và latency. Fixture 32 slot minh họa lựa chọn này. |
| ACK xác nhận ở đâu? | Tầng ứng dụng ACK sau DB commit. Radio link, broker session, app ACK và freshness là mốc riêng. |
| Tại sao AI ở ngoài actuator? | Rule V3 chạy tại ESP32 và giữ quyền điều khiển xác định. Advisory có thể thiếu dữ liệu, nhầm nuisance hoặc sai khi sang tập khác. |
| Hybrid luôn tốt hơn RF? | FR4019 cho Hybrid 0,500 và RF 0,667. UCI309 cũng có RF cao hơn. So sánh dùng cùng cohort, endpoint và điều kiện thiếu dữ liệu. |
| 0,889 trên bao nhiêu mẫu? | Bảy lượt Mendeley đã mở ở một phòng, không cộng thêm bản ghi theo giây hoặc pha khác thành số lượt mới. |
| Ground truth hiện đủ chưa? | Chưa có cohort mới với nhãn fire và nuisance độc lập, có protocol và onset đã xác minh. Weak label firmware dùng chẩn đoán, không suy luận cảnh báo sớm. |
| MQ‑2 đo gì trên biểu đồ? | Giá trị analog thô theo ADC. V4 có tỷ lệ chạm biên lớn; hiệu chuẩn khí và môi trường riêng cần trước bất kỳ quy đổi nồng độ nào. |
| Ý nghĩa UNKNOWN? | Advisory không đủ thông tin để ra quyết định. Báo coverage và UNKNOWN cùng confusion matrix; phân biệt gói đến muộn có ích cho lịch sử với frame đủ tươi cho live. |
| Mất Internet thì sao? | ESP32 xử lý cục bộ. Điện thoại có thể cấu hình qua BLE/OLED. Worker, Web, MQTT và thông báo cập nhật sau khi có đường truyền. |
| Kết nối mạng đã xác minh tới đâu? | Scan 3/3 online và offline, BLE offline và SoftAP lưu A, MQTT nhận lại. Fallback theo xác nhận chủ. Tự mở SoftAP do mất mọi profile chờ điều kiện thử. |
| Vận hành nhiều bo? | Mô phỏng đã có 1, 5, 20 và 100 thiết bị. Chưa đo phân bố tải, chi phí và latency production trên các mức đó. |
| Các thử nghiệm phần cứng nào còn mở? | Flame latency, relay/cutoff/reset timing, mất nguồn Outbox/ACK và NVS pressure chờ bàn thử. HW‑04 đã xác nhận hành vi, còn thiếu latency và jitter từng lượt. |

Tài liệu nền giữ trong [bộ Phase 10](../phase-10/DEFENSE_QA.md). Dùng [mục giới hạn](RESEARCH_LIMITATIONS_FINAL.md) và [ma trận chứng cứ](SCIENTIFIC_EVIDENCE_MATRIX.csv) khi chuẩn bị slide hỏi đáp.
