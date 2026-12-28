# Độ tin cậy cảm biến

| Probe offline | Ngưỡng một mẫu | Hai mẫu liên tiếp |
|---|---:|---:|
| Khớp ba frame WARNING lịch sử | 3/3 | 1/3 |
| Gắn cờ ở 32 điểm mô phỏng xung ADC lẻ | 32/32 | 0/32 |
| Mất MQ‑2 toàn bộ | 5.675 UNKNOWN | 5.675 UNKNOWN |
| Kẹt trần 4095 | 0/3 khớp WARNING | 0/3 khớp WARNING |

WARNING là nhãn firmware liên quan đến chính MQ‑2. Ba frame chỉ thuộc một lượt gas. Kết quả cho thấy điều kiện hai mẫu giảm nhạy với xung lẻ nhưng làm mất bằng chứng của một hoặc hai thời điểm. Tín hiệu kẹt trần vẫn trông hợp lệ theo biên độ, nên phải tách coverage kỹ thuật khỏi khả năng phát hiện. Đây là can thiệp mô phỏng trên bản sao trong bộ nhớ. Frame V4 giữ giá trị nguyên trạng.

Replay mới dùng 17 frame AUTO, mô phỏng firmware C++ cùng mã, lấy giờ nhận làm trục thời gian, giữ giá trị giữa hai frame. Ở offset 2,1 giây, host khớp 14/17 trạng thái, cờ quạt 16/17, bơm 16/17, còi 17/17. Biến thể mô phỏng DHT thiếu giữ chuỗi FIRE/SUPPRESSING của host. Biến thể Flame kẹt false chỉ thấy HOT ở host. Kết quả chịu giới hạn prehistory và sampling, là phân tích độ nhạy trên host với ngõ ra ảo, không đo hoạt động ngoài thiết bị thật. Baseline queue, RESET, outbox, cutoff và các replay cũ được kế thừa.

Profile host cho hai chính sách MQ‑2 xử lý batch 5.675 frame trong khoảng 2,79 ms median, 3,43 ms p95, CPU trung bình 3,13 ms. Peak Python traced khoảng 231 KB; không đại diện RSS hay tăng trưởng RAM trên ESP32.
