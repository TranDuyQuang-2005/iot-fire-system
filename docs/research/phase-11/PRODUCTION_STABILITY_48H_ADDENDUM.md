# Phase 11B — Phân tích khoảng thiếu dữ liệu và lỗi tác vụ

## Khôi phục tác vụ Windows

Task `AnTam Phase 11 48h closeout` ghi nhận lần chạy 22:08:51 ngày 01/01/2027, giờ Việt Nam, mã thoát 1. Kênh Task Scheduler Operational đang tắt. Lần lỗi chưa tạo log điều hướng output, báo cáo 48 giờ hoặc tệp ZIP tạm. Gói ban đầu khớp SHA-256, qua CRC và chứa ảnh chụp 21 phút, 115 mẫu.

Phép thử cục bộ chạy một script vô hại dưới cùng tài khoản và thư mục làm việc. Với executable `C:\WINDOWS/System32/cmd.exe`, ngay cả lệnh `echo` thử cũng thoát 1. Khi thay bằng đường dẫn Win32 chuẩn `C:\Windows\System32\cmd.exe`, script bắt đầu, in ra nội dung và ghi log thành công với cả hai kiểu dấu phân cách ở đích log. Khi chỉ đổi thư mục làm việc sang dấu gạch ngược mà giữ executable lỗi, tác vụ thử vẫn thoát 1. Kết quả tái hiện định vị lỗi ở đường dẫn executable của Action. File script và hai runtime được kiểm tra có mặt, thao tác ghi log thành công dưới cùng quyền, và sau sửa truy vấn Supabase chạy bằng cấu hình hiện có.

Action đã sửa dùng đường dẫn tạo từ `SystemRoot` và thư mục làm việc Win32. Principal Interactive/Limited và trigger gốc được giữ. Tác vụ này được chạy lại một lần lúc 22:22:07, trả 0, tạo hai tệp tổng hợp và log. Hiện không có lịch chạy tiếp theo. Bước cập nhật báo cáo và đóng gói dùng kết quả đã kiểm tra sau khi đọc dữ liệu.

## Khoảng gián đoạn có bằng chứng

- Cửa sổ truy vấn cố định 48 giờ, tất cả 237 bản ghi nằm trong ô một giờ đầu. Tổng chính xác khớp bộ phân trang.
- Sau mẫu cuối lúc **05:18:59,212 ngày 30/12/2026** đến biên **04:35:40 ngày 01/01/2027**, giờ Việt Nam, không có bản ghi nào. Đây là khoảng 47 giờ 16 phút 40,788 giây thiếu quan sát ở đuôi. Trong phần có dữ liệu, max giữa hai mẫu là 15.459 ms.
- Backend ghi **DEVICE_OFFLINE lúc 05:19:14,403 ngày 30/12** và không có ONLINE tiếp theo trước mốc chốt. Trạng thái tại cuối cửa sổ không cho phép đo thời điểm phục hồi hoặc xác định tổng thời gian gián đoạn vật lý.

## Phân tích lần giảm uptime

Ở hai mẫu kề nhau lúc **04:42:15,386** và **04:42:30,845 ngày 30/12**, uptime giảm từ **533.514 ms** xuống **8.059 ms** trong khoảng nhận **15.459 ms**. Giá trị ở mẫu liền trước là 521.429 ms, mẫu liền sau tăng lên 20.140 ms. Mẫu trước giảm còn rất xa ngưỡng quay vòng 32 bit của `millis()`; thời gian cần để quay vòng không phù hợp khoảng nhận quan sát. Không có OFFLINE hoặc ONLINE gần lần giảm, và sự kiện OFFLINE trong cửa sổ đến hơn 36 phút sau đó.

Mẫu giảm rồi tăng trở lại **phù hợp với một phiên uptime mới**. Đây là suy luận. Cửa sổ chỉ có loại sự kiện DEVICE_OFFLINE, không có boot ID lịch sử, log reset tại thiết bị hay mã nguyên nhân watchdog. Không thể phân biệt reset do nguồn, thao tác tại chỗ, watchdog hoặc thay đổi nguồn phát của cùng định danh chỉ từ dữ liệu này. [Báo cáo và chỉ số](PRODUCTION_STABILITY_REPORT.md) · [Nguồn trường uptime](../../../firmware/src/main.cpp) · [Các trường được lưu](../../../cloudflare/worker/src/data.ts)
