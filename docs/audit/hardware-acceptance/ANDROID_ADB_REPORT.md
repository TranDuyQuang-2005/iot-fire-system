# Android thật · ADB và Native WebView

Đã cài đúng gói debug tách biệt qua ADB và xác minh app gốc còn bản 1.1.0. Không uninstall hoặc xóa dữ liệu. Cổng 48765 được chuyển qua ADB USB reverse đến backend staging. Native WebView đăng nhập, render dashboard, chọn SIM, đọc REST telemetry và nhận bản tin SignalR qua phiên kiểm tra WebView độc lập.

Chỉ báo realtime đã đạt sau khi dùng mốc giờ backend staging. Máy Android nhanh hơn laptop khoảng 53 giây trong kiểm tra ban đầu. Lần tích hợp ESP32 thật cũng đã xác nhận dashboard realtime. Chỉ báo live đã tắt khi dừng staging. Screenshot chỉ vùng nội dung app staging. Logcat được lọc theo tiến trình ứng dụng và giữ số lỗi fatal. Chưa xác minh historical notification và command lifecycle trên Android thật.
