# Kiểm tra rò rỉ dữ liệu

- G5 bị loại ở cấp path trước khi parser đọc thành viên. G1–G4 chia theo group. Mỗi fold có hai nhóm fit, một nhóm chỉnh threshold và một nhóm chỉ scoring. Một lượt chỉ góp một dự báo cho mỗi tổ hợp horizon, phương pháp và lỗi. Biến thể lỗi cùng lượt không chia qua các nhóm.
- Input NIST dùng số liệu cảm biến causal với source timestamp và thời điểm đến đều trong horizon. Tên run, loại thí nghiệm, nhãn và trạng thái thiết bị không là đặc trưng. Chuẩn hóa Logistic fit bằng train. Cố định seed 2203 và tham số trước phép đánh giá này.
- Telemetry An Tâm dùng thứ tự nhận. Cửa sổ bốn dòng có purge bốn dòng ở hai ranh giới. Nguồn WebSocket và lịch sử không gộp để train. Không dùng firmware state/output làm đặc trưng AI dự báo cháy.
- Phân tích mọi biến thể theo group và cặp cùng lượt. Cờ hằng số MQ-2 theo toàn bộ snapshot chỉ dùng trong bảng chất lượng hồi cứu. Chỉ mục EN-54 khóa per-campaign cho bộ đánh giá sau này và chưa chạy inference. Khi đánh giá cần khóa protocol và xác nhận cách căn mốc theo từng phòng/thí nghiệm.
