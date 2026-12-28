# Tổng kết Phase 8

Đầu vào backend dùng được từ bộ hiện tại là DHT nhiệt/ẩm, MQ‑2 AO và Flame digital. MQ‑2 DO chỉ tồn tại ở pin map và Serial. Không cần thêm cảm biến để nghiên cứu chất lượng dữ liệu, phản ứng gas và advisory nhẹ. Native đồng thuận 3/3 frame WARNING trong một lượt gas đã xác nhận, chưa có cohort cháy/đối chứng để fit phát hiện cháy.

Hybrid temporal Phase 8 dùng mask và freshness nhân quả. Trên bảy lượt Phase 7 đã mở, trễ/đảo thứ tự tăng coverage từ 0/7 lên 7/7, với 4/4 fire, 1/3 nuisance. Mất gói kéo tới deadline và lỗi kết hợp tiếp tục 7/7 UNKNOWN. Khi dùng riêng T/RH, F1 thăm dò 0,889 với 4/4 fire và 1/3 nuisance. PM hỗ trợ trong benchmark lab nhưng chưa có căn cứ để yêu cầu nâng phần cứng hiện tại.

Hàng đợi durable trong mô phỏng tăng commit và nhận ACK, có thể giúp giữ dữ liệu nghiên cứu. Với ngắt 60 giây vẫn không có mẫu đủ mới cho AI ở deadline. C++ Twin giữ nguyên vệt điều khiển trong các kiểm tra advisory. Không có mô hình SHADOW_READY. Kiểm định độc lập và HW‑01–06 giữ BLOCKED. Các kết quả hardware, PROD, AI cutoff và khâu nhận lệnh được tách theo phạm vi. [Readiness](DEPLOYMENT_READINESS_ASSESSMENT.md) · [Giới hạn](RESEARCH_LIMITATIONS.md)
