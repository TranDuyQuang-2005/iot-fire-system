# Transport–AI trên cohort FR4019

Trên đúng tám lượt đã khóa, so nguồn sạch với ba kiến trúc bị cùng lỗi RH mất sau 62 s, gián đoạn 31/43 s, và budget 12/24 slot. Gói ưu tiên theo nhịp cố định, không biết nhãn hay nội dung. Commit đến hạn, mẫu nhiệt/RH mới, tuổi gói mới nhất, thứ tự và ACK được lưu theo run. Kết quả F1 tính đúng thời điểm 120 s. Trace Twin dùng firmware thật trên fixture thích hợp, tách khỏi đánh giá cháy có nhãn vì thiếu ánh xạ MQ‑2 và Flame.

| 24 slot, outage 31 giây | Gói tới hạn/968 | Gói cuối cùng | Nhiệt gần hạn | RH gần hạn | Tuổi gói mới nhất trung bình | F1 Phase 5 | Coverage |
|---|---:|---:|---:|---:|---:|---:|---:|
| Nguồn sạch | 968 | 968 | 280 | 280 | 0 s | 0,500 | 100% |
| Gửi một lần | 672 | 672 | 136 | 0 | 0 s | 0,000 | 100% |
| Durable FIFO | 816 | 848 | 128 | 0 | 4 s | 0,000 | 100% |
| Giữ chỗ thích nghi | 784 | 800 | 96 | 0 | 2 s | 0,000 | 100% |

FIFO có 56 bản đến theo seq cũ hơn watermark và giữ chỗ thích nghi có 152. Archive vẫn giữ mẫu đã commit cho cửa sổ phân tích causal. Khi outage 43 giây, cả ba phương pháp vận chuyển cho coverage 0% của Hybrid ở cả hai budget. Ở ca này gói mới nhất của send-once có thể vừa tới hạn, nhưng không đủ chuỗi dày, đã mất RH và không có history gần hạn đủ điều kiện.

Đây là bằng chứng lặp ghép trên nguồn khác cho thấy phục hồi nhiều packet có ích với khâu giao nhận nhưng không bảo đảm F1 cao hơn. Kết quả EN‑54 Phase 4 vẫn đúng trong phép thử riêng của nó. Độ mới, thứ tự và nội dung theo kênh giúp giải thích chênh lệch. [Bảng so Phase 4–5](PHASE_4_VS_PHASE_5_COMPARISON.csv)
