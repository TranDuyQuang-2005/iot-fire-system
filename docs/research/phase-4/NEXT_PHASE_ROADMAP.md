# Điều kiện cho Phase tiếp theo

1. Xác nhận quy ước `mSeconds` từ người phát hành hoặc log capture gốc. Xây protocol mới với một cohort chưa chấm.
2. Đăng ký nguồn có log onset và thời gian exposure. Bổ sung nhóm theo site, vật liệu và nuisance. Giữ tập đánh giá cuối đóng khi phát triển.
3. Kiểm ngưỡng reliability theo từng kênh với đủ run độc lập. Đặt mục tiêu recall và false-alert/cửa sổ trước khi chấm, rồi báo đường risk–coverage.
4. Thu log chỉ đọc dài hơn nếu có thêm thiết bị hoặc phiên. Chỉ đánh giá drift MQ‑2 khi có chuẩn tham chiếu và dải hoạt động.
5. Thử chính sách F05 trên bench đã cô lập và đo NVS, vòng lặp retry, mất nguồn giữa commit/ACK. Dùng kết quả để quyết định giữa FIFO và giữ chỗ thích nghi.
6. Mở rộng assertion theo rule/guard và Twin-to-ESP32 ngoài NORMAL sau khi nghiệm thu an toàn HW‑01–06.
