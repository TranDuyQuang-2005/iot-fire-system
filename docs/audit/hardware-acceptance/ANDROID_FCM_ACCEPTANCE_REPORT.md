# FCM Android staging

Không có project Firebase staging hoặc file cấu hình tương ứng. Bản thử USB tắt Push chủ động. Bản thử ban đầu đăng nhập được nhưng native crash vì FirebaseApp mặc định chưa khởi tạo; bản sửa tách flag staging và chạy lại đăng nhập/REST/SignalR WebView. Production giữ flag push. FCM-01–08 BLOCKED, gồm delivery, notification nổi, resume/cold start, deep-link, duplicate và historical suppression.
