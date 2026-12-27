# Multi‑WiFi trên ESP32 production

Chủ thiết bị xác nhận cửa sổ bảo trì. Windows Mobile Hotspot được bật ở 2,4 GHz làm mạng B. Nguồn Wi‑Fi A giữ hoạt động. Thông tin mạng được chủ thiết bị nhập cục bộ vào Android.

Android báo kết nối Wi‑Fi và lưu hồ sơ B. Chủ thiết bị xác nhận đã bật Ghi nhớ mạng. Windows quan sát một client có IPv4 khớp phần định danh trạm ESP32 từ MQTT client ID. EMQX thấy phiên mới và Worker nhận telemetry trở lại. Quan sát đầu tiên có IPv4 → frame mới khoảng 3,85 giây; IPv4 → thấy phiên MQTT mới khoảng 4,40 giây. Khoảng cách hai frame Worker quanh lần chuyển là 4,995 giây. Không có mốc chạm đủ tin cậy để tính thời gian từ thao tác gửi đến DHCP.

Phiên BLE tiếp theo đọc được ba nút hồ sơ. Chủ thiết bị xác nhận cả A và B còn trong danh sách. Sau khi tắt riêng B, ESP32 tự chọn lại A. Chủ thiết bị xác nhận nhãn Gần nhất ở A và chọn giữ B. Windows Hotspot đã quay về Off và Band Auto.

| Phép đo | Kết quả |
| --- | ---: |
| B Off → quan sát phiên MQTT mới | 20,799 giây |
| B Off → frame Worker khôi phục | 21,045 giây |
| Khoảng cách frame Worker qua failover | 24,100 giây |
| Từ sự kiện OFFLINE đến ONLINE qua WebSocket | 9,124 giây |
| Lượt thử có kết quả | 1/1 chuyển A → B và 1/1 trở về A |

Epoch 60 giữ nguyên quanh lần hồi phục. Sequence trước/sau khoảng trống là 219/230. Không có phép đo IP đối với A từ laptop và chưa thực hiện thử sai mật khẩu, thao tác sửa ưu tiên, xóa hồ sơ, thử đủ năm/kịch bản thứ sáu hoặc lưu qua reboot. Không coi lượt lưu B là lượt kết nối tạm thời. Hồ sơ B được giữ theo quyết định của chủ thiết bị.
