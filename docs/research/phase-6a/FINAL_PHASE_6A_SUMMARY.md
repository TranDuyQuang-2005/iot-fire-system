# Tổng kết Phase 6A

Đã truy xuất **6.105 bản ghi** ở bốn bảng của ESP32_001, trong đó **5.675 mẫu cảm biến** từ 09/12/2026 15:47:37.259 đến 28/12/2026 05:57:00.623 UTC. Lịch sử event bắt đầu 17/11. Toàn bộ bốn bảng đọc được khớp exact count trước/sau. Watermark trả 403.

**MQ‑2 có biến thiên trong lượt thử đã xác nhận.** 5.672 mẫu ở 4095, ba mẫu còn lại là 158, 153 và 159, theo hai nhịp giảm–phục hồi trong **một lượt thử khí**. Có 124 cụm truy vết gồm sensor, sự kiện và hoạt động vận hành, 34 cụm còn mẫu trong cửa sổ ±300 s. Gas exposure xác nhận theo chủ dự án 1. Ground truth cháy độc lập 0. Dataset mở rộng từ quan sát NORMAL ngắn sang lịch sử đa trạng thái và nhiều loại log. Dòng ADC ngoài đầu thang vẫn rất hiếm.

Thử nghiệm anomaly theo nhóm phiên cho thấy riêng AO temporal đánh dấu 3/3 mẫu WARNING, IF nền không nhận ra ba mẫu này. Hybrid cũng đánh dấu 3/3 và tạo thêm 53 alert ngoài nhãn WARNING. Coverage cao chưa đủ xác nhận khả năng phát hiện. Cùng lesson từ nghiên cứu cũ, phải giữ riêng kết quả ngoại miền, nhãn firmware và xác nhận vật lý.

Đã chạy hai fixture Twin trên host từ lịch sử và ghi cả điểm khớp lẫn sai lệch. Chưa có cơ sở cho hiệu chuẩn MQ‑2, dự báo cháy sớm hoặc quyết định mới cho F05. [Thống kê đầy đủ](MQ2_FULL_HISTORY_ANALYSIS.md) · [Ablation](MQ2_ABLATION_STUDY.md) · [Giới hạn](REMAINING_ISSUES.md)
