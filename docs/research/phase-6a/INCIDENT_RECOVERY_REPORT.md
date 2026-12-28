# Khôi phục các cụm sự kiện

Định danh cụm nghiên cứu theo họ sự kiện và hoạt động. Nhóm nhãn FIRE của backend với marker state/flame gần nhau trong 45 giây. Gas/smoke, lệnh và trạng thái nhiệt/chất lượng dùng khoảng cụm 90 giây. Các họ được giữ riêng và có thể chồng cửa sổ. Connectivity ghép lần OFFLINE đầu cho đến marker ONLINE tiếp theo nếu có, không suy ra thời gian offline liên tục trong khoảng giữa. Telemetry gap chỉ đánh dấu khoảng không có mẫu. `DEPLOYMENT_SMOKE` là marker kiểm tra triển khai, loại khỏi sự kiện khói cảm biến.

| Loại | Cụm |
|---|---:|
| Kết nối | 58 |
| Lệnh hoặc thay đổi ngõ ra | 21 |
| Gas/smoke | 15 |
| Lệnh chế độ | 11 |
| State/event liên quan cháy | 8 |
| Khoảng cách telemetry | 7 |
| RESET | 4 |
| **Tổng** | **124** |

94/94 Alert có log event đồng loại trong 2 giây ở thời điểm backend nhận, được dùng để đối chiếu thay vì tính thêm incident. 90/124 cụm không có SensorReadings trong cửa sổ ±300 giây. Trong 15 cụm gas/smoke, 3 có telemetry gần marker. Trong 8 cụm safety_fire, 5 có telemetry gần marker. Các ca ngày 09/12 có FIRE/POST_FIRE và một số đầu ra thật được **báo bởi firmware**, chưa có nhãn vật lý. Các ca cũ có event từ tháng 11 nhưng lịch sử cảm biến bắt đầu 09/12, nên không trích được đoạn cảm biến cho phần lớn.

**I123** được chủ dự án đối chiếu và xác nhận là thử khí ngày 28/12 khoảng 12:50:40–12:51:08 ICT. Trong cửa sổ ±30 giây quanh marker, có 11 dòng, trong đó 5 dòng nằm giữa marker đầu và cuối. Các cửa sổ ±60/120/300 có 17/29/65 dòng. Nhật ký nội bộ đính kèm marker cụ thể của toàn bộ cụm và trace cảm biến trước/trong/sau. Dữ liệu giữ nguyên khoảng trống. Bảng GitHub đã thay thời gian tuyệt đối bằng ngày tương đối và mã cụm nghiên cứu.
