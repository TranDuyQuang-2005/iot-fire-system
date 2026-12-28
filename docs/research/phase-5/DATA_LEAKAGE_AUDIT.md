# Audit độc lập và phạm vi test

- Commit code protocol `4829550`. Commit manifest `0feb86f` trước thời điểm chương trình đọc workbook đích. Đối chiếu UTC và digest trong `TARGET_OPENED.json`. SHA‑256 code văn bản dùng LF chuẩn hóa. SHA‑256 raw/model theo byte gốc.
- G1/G2 fit, G3 calibration, G4 selection. G5 và mọi cohort EN‑54 đã mở không tham gia lựa chọn Phase 5. Tám workbook FR4019 chỉ dùng metadata thử nghiệm và hash file trước freeze, chưa nhập giá trị cảm biến. Bốn workbook pilot đã xem trước được khóa ngoài target.
- Độ dài cửa sổ, biến sử dụng, phạm vi sensor, cùng fault injection, mô hình, ngưỡng, label definition, abstention, transport và seed nằm trong manifest. Các bảng hậu nghiệm giữ riêng và không được dùng để chỉnh lại.
- Đơn vị thống kê là run. Bootstrap phân tầng fire/nuisance giữ cặp phương pháp trên cùng run. Số khoảng 95% là mô tả theo một target nhỏ, chưa mô hình hóa biến thiên giữa phòng, thử cùng loại và quan hệ site.
- Thời điểm hành động t=0 được dùng trong benchmark do nguồn công bố. Mốc gốc khác nhau theo nguồn và không khẳng định việc phân đoạn tương đương trong sản phẩm thực. Phase 5 không đặt giả thuyết riêng theo loại vật liệu sau khi xem nhãn.
