# Giới hạn nghiên cứu

- Một thiết bị, thời gian quan sát ngắn, chủ yếu điều kiện NORMAL. Không có nhãn cháy độc lập. ADC bão hòa, không có DO và chưa đánh giá được drift. Dữ liệu lịch sử dùng thời điểm nhận.
- NIST G1–G4 là nhóm phát triển và đánh giá khám phá trong cùng chương trình thí nghiệm. NIST G5 cũ được giữ khóa. FR4019 đang ở bước xác nhận schema. EN-54 đã khóa nhóm theo campaign, chưa có kết quả đánh giá độc lập và chưa xác minh tương thích phép đo với NIST hay An Tâm.
- Các biến thể lỗi trên cùng lượt là phép đo ghép cặp. Khoảng min–max bốn nhóm là độ biến động quan sát. Mỗi dòng cảm biến không phải một mẫu độc lập.
- Hệ điều hành, driver, GPIO, nguồn, relay và timing vật lý nằm ngoài host parity. HW-01–06 còn BLOCKED.
- Benchmark lưu trữ dùng kích thước bản ghi giả định và tick ảo. Đo bộ nhớ bằng tracemalloc chỉ bắt phần allocation Python. Không có phép đo heap ESP32, latency hay CPU production trong đợt này.
- Advisory trong Phase 3 dùng mô hình phát hiện bất thường nhiệt/ẩm riêng. Hai miền NIST và ESP32 không chia sẻ trực tiếp kênh khí hay mô hình phân loại.
