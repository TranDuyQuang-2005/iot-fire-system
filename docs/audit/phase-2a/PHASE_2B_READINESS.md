# Checklist Phase 2B

- [x] Mã tiếp nhận public, simulation và schema real-ready có kiểm tra provenance.
- [x] Hai dataset public quyền rõ và hash đã xác minh; trace Twin chuẩn hóa được.
- [x] Có candidate model, baseline, split plan, metric và kiến trúc AI tư vấn.
- [x] Hai cửa sổ thu môi trường bình thường đã được phê duyệt. Có 12 mẫu UART và 15 mẫu MQTT đã bút danh, hợp lệ theo schema.
- [ ] Có phê duyệt và phương án quản lý truy cập cho dữ liệu lớn hơn kèm nhật ký incident độc lập.
- [ ] Có đủ mẫu cháy, nuisance và lỗi đã xác minh độc lập để lập holdout thực tế. Kiểm tra dùng dữ liệu đã có hợp lệ, không tổ chức cháy để tạo dữ liệu.
- [x] Thu và kiểm năm workbook SB112 theo giấy phép CC BY 4.0. Chưa có mốc onset đủ để khóa target dự báo.
- [ ] Đối chiếu log time sync giữa các cảm biến SB112 và tìm nhật ký độc lập theo lượt. Xác định kho Mendeley V1 cung cấp thời điểm onset hoặc chỉ nhãn stage.
- [ ] Đối chiếu Twin với một ESP32 và lấy sai số clock/actuator.
- [ ] Chốt prediction horizon theo cadence và onset, khóa split/benchmark trước huấn luyện.
- [ ] Chốt điều kiện đánh giá shadow và review kết quả thực nghiệm trước tích hợp nào có ảnh hưởng vận hành.
