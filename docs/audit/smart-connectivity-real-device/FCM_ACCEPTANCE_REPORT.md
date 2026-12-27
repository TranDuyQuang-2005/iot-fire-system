# Firebase Cloud Messaging

APK production đúng Firebase project. Android đã cấp quyền thông báo. Các channel tồn tại với importance `system=3`, `warning=4`, `fire_critical=5`. Đối chiếu được đúng một bản ghi token active theo model thiết bị; timestamp đăng ký của cùng bản ghi cập nhật ngay sau lượt khởi động lại ứng dụng có kiểm soát. Không xuất token.

Đã gửi **một** thông báo TEST vô hại đến đúng token này khi An Tâm ở nền. FCM HTTP v1 trả 200, thời gian gọi đến phản hồi khoảng 334 ms. Không thấy tag/notification record của app hoặc nội dung TEST trên Android trong khoảng quan sát. Trạng thái giao tới thiết bị là **UNVERIFIED**. Thời gian 334 ms đo phản hồi API, chưa đo độ trễ nhận trên điện thoại.

Ca này thử transport trực tiếp, không tạo bản ghi sự kiện cháy, cảnh báo hoặc lệnh trong app. Chưa có Firebase staging phù hợp để kiểm foreground, Android khóa màn hình, vuốt khỏi Recent Apps, Force Stop, khôi phục Internet, âm thanh/rung, deep-link, dedupe hoặc lọc sự kiện lịch sử. Force Stop được sử dụng trước khi mở lại app để đối chiếu đăng ký token, chưa thử delivery trong trạng thái Force Stop. [Firebase Android receive](https://firebase.google.com/docs/cloud-messaging/android/receive-messages) · [FCM HTTP v1](https://firebase.google.com/docs/cloud-messaging/send/v1-api)
