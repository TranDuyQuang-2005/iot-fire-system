# Độ đầy đủ và giới hạn snapshot

Cả bốn bảng sau lọc thiết bị, timestamp và biên ID đều khớp count exact ở đầu và cuối export. Page audit ghi ID đầu/cuối mỗi trang. Validator xác nhận ID là số nguyên, tăng nghiêm ngặt, không trùng và không vượt biên. Không có timestamp lọc bị null trong bốn bảng. SensorReadings không có bản ghi trùng ReceivedAt. REST không cung cấp MVCC snapshot chung cho các bảng, vì vậy giờ cập nhật của trạng thái lệnh/ACK có thể phản ánh thời điểm đọc. Chỉ các dòng có timestamp và ID trong biên được tính.

| Dấu vết thời gian | Kết quả |
|---|---|
| Ngày UTC có SensorReadings | 09/12 có 533 dòng, 27/12 có 3.015, 28/12 có 2.127 |
| Ngày UTC trống giữa lịch sử | 10–26/12 |
| Khoảng trống lớn nhất | 09/12 17:11:25.263 đến 27/12 07:55:54.284 UTC, khoảng 17 ngày 14 giờ 44 phút 29 giây |
| Khoảng trống thứ hai | 27/12 08:00:54.001 đến 15:35:27.007 UTC, 7 giờ 34 phút 33 giây |
| Nhịp lấy dữ liệu đã lưu | Median 10,051 giây, 7 khoảng vượt 3 lần median, 4 khoảng vượt 60 giây |
| Mốc boot suy luận | 10 lần uptime giảm trên 10.000 ms, 12 đoạn uptime/gap được đánh dấu. Không có boot ID lịch sử để xác minh từng lần. |

Source repository mô tả Worker persist NORMAL khoảng 10 giây và ghi nhanh hơn khi trạng thái thay đổi. Worker có cấu hình xóa SensorReadings cũ hơn 30 ngày, nhưng Phase 6A không đọc log cleanup để kết luận dòng nào đã bị xóa hoặc có từng tồn tại. Events/Alerts/Commands bắt đầu sớm hơn SensorReadings. Khoảng không có dòng trong DB có nhiều giải thích khả dĩ như không lưu, ngắt kết nối hoặc dữ liệu đã hết lưu. Khoảng trống tự nó không chứng minh mất gói hay offline. Snapshot đại diện **toàn bộ lịch sử còn đọc được trong bốn bảng ở mốc khóa**. [Worker retention ở checkpoint gốc](../../../cloudflare/worker/README.md)
