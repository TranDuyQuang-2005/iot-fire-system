# Provisioning tự động

Firmware đọc năm Wi-Fi profile, ưu tiên mạng đã dùng gần nhất, sau đó theo priority và thời điểm thành công. Mỗi lần thử mạng đã lưu tối đa 11 giây. Sau một vòng khoảng 55 giây cho đủ năm hồ sơ hoặc ngay khi chưa có hồ sơ, thiết bị có thể mở phiên nếu Rule Engine cho phép và OLED sẵn sàng. Thiết bị phát SoftAP và cho phép phiên BLE. Khi đã ghép được Wi-Fi, việc broker hoặc Internet gián đoạn không kích hoạt SoftAP.

Khi bo vẫn kết nối Wi-Fi, điện thoại ở gần có thể gửi yêu cầu mở phiên qua BLE. Yêu cầu chỉ làm bo hiển thị mã ngẫu nhiên và mở cửa sổ tạm thời. Không cần API cloud, nút vật lý hay cáp USB trong luồng đổi Wi-Fi thông thường. Gói kích hoạt không chứa SSID hoặc mật khẩu. Cấu hình yêu cầu PoP OLED trên phiên ứng dụng đã xác thực. USB Serial vẫn là phương thức kỹ thuật dự phòng.

Phiên tối đa 5 phút, cooldown 2 phút sau khi đóng, tối đa một chủ phiên. Mật khẩu sai không đổi hồ sơ đã lưu. Thử Wi-Fi mới chờ GOT_IP đúng SSID, ghi namespace antam-net sau khi thành công. Giao diện đóng sau khi trả kết quả. Khi Rule Engine thu hồi quyền, task mạng kết thúc phiên và hủy thử kết nối chưa commit.

Hoạt động BLE ở trạng thái chờ chỉ quảng bá và nhận yêu cầu mở cửa sổ. Profile và Wi-Fi credentials bị khóa cho đến khi protocomm xác thực. Các kịch bản thực địa chưa nghiệm thu.
