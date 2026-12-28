# Tổng kết Phase 4

Đã chuẩn hóa 727.138 dòng của 98 lượt EN‑54, căn chỉnh bốn workbook FR4019 và thu 749 quan sát An Tâm mới qua GET/WebSocket. Large Scale 3 có 20 lượt độc lập theo campaign sau loại ba lượt nhãn mâu thuẫn có cùng prefix. Small Scale chưa đủ cửa sổ thời gian 120 giây theo đơn vị đã khóa.

V5 duy trì coverage 100% trong lỗi phối hợp so với 0% của gate toàn cục. Trên Large Scale 3 sạch, V5 giảm FP từ 10 xuống 8 và tăng FN từ 1 lên 2 so với RF. Các cấu hình cải tiến không cho lợi ích nhất quán trên mọi fault. So ghép transport–AI, durable FIFO nâng số gói có mặt đúng deadline từ 1.620 lên 2.000/2.420, F1 V5 từ 0,522 lên 0,750 trong kịch bản phối hợp.

126 thử nghiệm queue làm rõ đánh đổi giữa mất sự kiện nghiêm trọng và tổng mất. Năm kịch bản Twin cho 81 frame tái lập, lấp tám dòng chuyển còn thiếu trong ma trận Phase 3 ở cấp harness và giữ 243/243 đối chiếu advisory. HW‑01–06 vẫn BLOCKED. Chưa có phê duyệt từ dữ liệu cho hiệu quả cháy sớm, F05 production hoặc kiểm định cross-site.

[Bàn giao và tái lập](REPRODUCIBILITY_GUIDE.md) · [Đăng ký công việc](PHASE_4_TASK_REGISTRY.csv) · [Giả thuyết](RESEARCH_NOVELTY_UPDATE.md).
