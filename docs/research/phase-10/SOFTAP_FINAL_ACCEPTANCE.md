# Nghiệm thu SoftAP và captive portal

Phase 9 xác nhận SSID fallback xuất hiện khi ESP32 offline và chủ thiết bị nhìn thấy tên setup cùng nhãn mật khẩu trên OLED. Chủ thiết bị đã thử nhập thông tin và bấm lưu nhưng chưa thấy phản hồi. Broker và Supabase khi đó chưa có dữ liệu mới. Điều này không chứng minh hồ sơ NVS đã ghi hay chưa.

Trong source, route HTTP trả trạng thái accepted sau xác thực và kiểm dữ liệu, sau đó network task chạy association/DHCP. Profile chỉ được commit sau khi nhận IP hợp lệ; nhánh lỗi thử lại các profile cũ. Sau khi association thành công có khoảng đóng phiên; kênh SoftAP/STA và kết nối Android có thể ảnh hưởng khả năng nhận trạng thái. Chưa có trace HTTP và STA tương quan để chọn nguyên nhân cho ca thật.

Ứng viên sửa điểm phản hồi xác định được ở portal. Trạng thái hiện ngay cạnh nút lưu và được đặt trước lúc chờ HTTP. Bài kiểm mock xác minh yêu cầu connect được gửi, password được xoá khỏi ô sau lượt gửi, kết quả thất bại hiển thị và form có thể dùng lại. Semantics ghi NVS và guard giữ nguyên. Chưa nghiệm thu portal trên image mới.

Để nghiệm thu end-to-end cần cửa sổ bảo trì được xác nhận, một mạng hợp lệ, giữ hồ sơ gốc và quan sát HTTP, STA/DHCP, DNS, TLS, MQTT, Supabase và Android/Web. Mất toàn bộ AP có chủ đích chỉ trong cửa sổ đã chuẩn bị. [Phase 9](../phase-9/PRODUCTION_RECHECK_2026-12-29.md)

## Phát hành An Tâm 1.3.1

Portal có giao diện tự chứa, ẩn mã OLED và mật khẩu, hỗ trợ hiện mật khẩu, kiểm dữ liệu trước khi gửi. Kiểm thử HTTP giả lập xác nhận báo trạng thái ngay, xóa mật khẩu và hiển thị thất bại có thể thử lại. Portal trên bo af01c21 đã mở sau cooldown trong lượt đo qua COM7. Kết quả thật từ portal đến MQTT PASS_REAL ở lượt 2. Portal xác thực OLED, chủ chọn A từ danh sách và xác nhận thông báo đã kết nối Wi-Fi và lưu. COM7 ghi MQTT Connected, EMQX thấy một phiên và Supabase có thêm mẫu. Lượt 1 timeout Wi-Fi 39 trước association/IP, rồi tự quay về hồ sơ đã lưu. Việc tự mở SoftAP khi toàn bộ mạng đã lưu không truy cập được là phép thử riêng.
