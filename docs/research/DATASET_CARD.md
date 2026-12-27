# Dataset card

`PUBLIC_REAL` dùng cho benchmark ngoại miền và khảo sát nguồn. `AN_TAM_REAL` chỉ hỗ trợ kiểm tra chất lượng và khảo sát bất thường không nhãn. `SIMULATED` dùng để kiểm tra hộp công cụ và độ nhạy lỗi có kiểm soát. Điểm số giữa ba miền phải báo riêng.

Schema chuẩn kế thừa từ `docs/audit/phase-2a/DATA_SCHEMA.json`. Đơn vị nhóm gồm run NIST, site/series nếu nguồn công khai có, thiết bị và cửa sổ thời gian cho telemetry, scenario cho trace Twin. Script chất lượng bổ sung cờ dưới `features.research_quality_flags`. Tên thiết bị được thay mã nghiên cứu. Gói bàn giao có bảng số đo và subset NIST G1–G4 tương ứng các đặc trưng đã dùng, kèm nguồn và SHA-256. G5 giữ tại nguồn nguyên trạng.

FR4019 đã tải và đọc được bốn workbook MHN06/22/40/41. Instruments có nhiệt/ẩm và aerosol, Sensors có CO ppm, PE, ion và timestamp theo vị trí, Velocity có vận tốc và nhiệt độ. Các đồng hồ có mốc âm và dải khác nhau. Cần xác nhận ngữ nghĩa onset từ ghi chép thí nghiệm, cân bằng nhóm và cố định quy tắc căn chỉnh trước khi dùng để đánh giá.

EN-54 đã kiểm checksum do Zenodo công bố và xác minh 98 lượt, 727.138 dòng, 52 fire và 46 nuisance. Chỉ mục khóa ở cấp lượt theo campaign gồm Large Scale 1–2 để phát triển, Large Scale 3 giữ đánh giá theo campaign cùng địa điểm (12 fire, 11 nuisance), Small Scale dành cho kịch bản đổi site/scale (16 fire, 17 nuisance). Các CSV ghi kênh MOX, CO, CO₂ và PID, với cột thời gian giây ở nhóm lớn và mili giây ở nhóm nhỏ theo header. Các CSV chưa thấy cột nhiệt/ẩm dù hệ đo được mô tả có cảm biến này. Cần xác minh đơn vị và căn mốc trước khi so với TN1947. Chưa huấn luyện hay chấm điểm trên EN-54. [Nguồn công khai](https://doi.org/10.5281/zenodo.5707399)
