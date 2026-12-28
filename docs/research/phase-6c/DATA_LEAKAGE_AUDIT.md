# Kiểm soát rò rỉ Phase 6C

- Sáu block chồng cửa sổ của V3 giữ nguyên. Gộp các block nếu một liên kết cùng phiên bắc qua nhiều block, trước khi tạo tập chia mới. 21 nhóm mô tả không phải đơn vị độc lập đã kiểm định.
- Cửa sổ trước/sau dùng mô tả hồi cứu. Các đặc trưng sử dụng phần sau của incident và nhãn trạng thái firmware nằm ngoài feature của mô hình tiên đoán. Đối chiếu MQ‑2 với WARNING chỉ là weak agreement: hai biến liên quan trực tiếp đến cùng hệ thống quy tắc.
- UCI 270 khóa train batch 1–5, validation 6–7, test 8–10. Phiên bản UCI 224 và UCI 270 có chung dữ liệu nguồn, vì vậy không được dùng 224 để kiểm định độc lập cho 270. Concentration, class, batch và thời gian không đưa vào feature. Lọc trùng vector exact trước scoring theo quy tắc đã đóng băng. Phần test sẽ giữ nguyên sau khi ghi threshold validation. Đánh giá theo batch riêng và gộp đều được ghi.
- Mendeley v1/v2, nhiều node và nhiều frame tại cùng một sự kiện thuộc cùng nhóm thực nghiệm. Hai tệp cần so trùng thời gian, scenario và bản ghi theo node trước khi tính run. Các test đã mở của Phase 5 và 6B giữ vai trò kết quả lịch sử.
