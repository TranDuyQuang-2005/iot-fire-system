# Toàn bộ lịch sử MQ‑2 AO

Đường dữ liệu đã đối chiếu giữa firmware, Worker và schema production. `readMQ2Average()` đọc `analogRead(MQ2_AO)`; độ phân giải 12 bit. Firmware ghi `sensors.mq2Analog` vào `smokeRaw`, Worker lưu vào `SensorReadings.SmokeRaw`. `MQ2_DO` được đọc trên firmware và có trong log Serial, không có cột tương ứng trong snapshot Supabase. Giá trị được giữ ở thang ADC raw.

| Thống kê | Kết quả |
|---|---:|
| Dòng có AO | 5.675/5.675 |
| Min / max | 153 / 4.095 |
| Mean / median | 4.092,918 / 4.095 |
| P1, P5, P25, P50, P75, P95, P99 | Cùng 4.095 |
| Giá trị phân biệt | 153, 158, 159 và 4.095 |
| 4.095 | 5.672/5.675, 99,9471% |
| Khác 4.095 | 3/5.675, 0,0529% |
| Đoạn đầu thang dài nhất theo quy tắc gap | 4.491 mẫu liên tiếp trong 12 giờ 34 phút 41,958 giây, từ 27/12 17:15:56.169 đến 28/12 05:50:38.127 UTC |

Hai đợt quan sát nằm trong **cùng lượt thử khí đã được chủ dự án xác nhận**, I123. Đợt thứ nhất có 158 lúc 05:50:42.211 và 153 lúc 05:50:44.172 UTC rồi trở về 4.095 lúc 05:50:46.212. Đợt thứ hai có 159 lúc 05:51:06.295 rồi trở về 4.095 lúc 05:51:08.327. Mức giảm quan sát lớn nhất từ nền tới 153 là 3.942 count, và mức giảm giữa hai mẫu kề lớn nhất là 3.937 count. Cả ba mẫu thấp đều có `SmokeLevel=CRITICAL` và `SystemState=WARNING`. Cả 5.560 dòng NORMAL và 112 dòng FIRE/SUPPRESSING/POST_FIRE đều ở 4.095. Hai nhãn SMOKE_WARNING trong Events có OccurredAt 05:50:40 và 05:51:04 UTC.

Phiên, ngày, tuần ISO và tháng được thống kê riêng trong bảng cục bộ. Cả ba số thấp tập trung ở ngày 28/12 UTC và phiên suy luận 12. Không có bằng chứng AO đa dạng trên các điều kiện khác từ snapshot này. Pearson AO–nhiệt −0,031, AO–ẩm −0,034 và nhiệt–ẩm 0,559 chỉ là mô tả theo mẫu. Hai hệ số AO phụ thuộc ba điểm trong một lượt thử.
