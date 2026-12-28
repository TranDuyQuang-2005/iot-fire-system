# Kiểm soát data leakage Phase 7

1. Khóa split, hash CSV, mã feature/model, tập kênh, fault, ngưỡng validation và endpoint trước fit. Commit khóa được tạo trước khi mở giá trị test. TEST_OPENED.json ghi hash model và ngưỡng trước khi đọc feature thô thuộc test.
2. Split theo lượt và site đơn. Chín node của mỗi lượt cùng partition, v1 và v2 không được đếm riêng. Lượt raw-only không lấy làm nguồn nhãn hoặc dữ liệu fit.
3. Các khoảng thời gian nguồn cho từng trial không chồng lấn, kể cả baseline trước trial và thời gian còn lại đến cửa sổ cuối. Feature chỉ đọc mẫu ghi nhận đến deadline. Thử lỗi chặn đọc packet chưa đến, bỏ trùng node–tick và dùng giới hạn độ cũ. Không điền giá trị từ tương lai.
4. Chỉ dùng kênh đo của CSV gốc trong model. Nhãn, mã lần lặp, ngày, vị trí node và timestamp tham chiếu tuyệt đối không đi vào feature. Curated có clock có thể đi trước mẫu raw nên chỉ dùng làm annotation.
5. Điểm t_ref +120 giây là endpoint hồi cứu theo annotation. Cửa sổ vào model causal nhưng việc chọn giờ đánh giá có dùng lịch sử thí nghiệm. Các kết quả không suy trực tiếp thành tỉ lệ cảnh báo của luồng trực tuyến liên tục.
6. Model, hiệu chuẩn và ngưỡng được giữ cố định sau khi test mở. Giữ các benchmark Phase 0–6C để đối chiếu phạm vi, không tái dùng test cũ để tối ưu Phase 7.

[Khóa protocol](PHASE7_PROTOCOL_LOCK.json)
