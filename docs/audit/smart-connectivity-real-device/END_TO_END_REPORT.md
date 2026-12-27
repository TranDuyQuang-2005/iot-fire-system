# Quan sát production end-to-end

Trước phép thử, Android Dashboard báo Đã kết nối. Worker health/REST trả 200, WebSocket bắt tay 101 và có frame thật của ESP32_001. Supabase trả các bản ghi gần thời điểm kiểm. Firmware test giữ Rule Baseline V3 với 141 rule và 33 chuyển trạng thái.

Trong lượt A → B, broker ghi nhận phiên mới và Worker tiếp tục phát telemetry. Quá trình B Off → A có trạng thái OFFLINE rồi ONLINE qua WebSocket. Mốc lấy dữ liệu trước/sau lần hồi phục giữ boot epoch 60; sequence 219 lên 230. Những mẫu nằm trong khoảng mất realtime không được quan sát. Các cờ bơm/quạt/còi đều OFF trong trace chuyển mạng. Không phát lệnh điều khiển hoặc sự kiện cháy mô phỏng.

Độ lệch đồng hồ laptop so với thời gian HTTP phía dịch vụ khoảng 53–54 giây trong cửa sổ. Thời gian giữa thao tác laptop và quan sát MQTT/IPv4 dùng cùng đồng hồ laptop. Khoảng cách giữa hai telemetry tính bằng timestamp Worker. Chưa đo latency đồng nhất từ mốc chạm Android, DHCP, MQTT và Web vì không có trace chung cho từng mốc.

Sau khôi phục, trình duyệt headless tải Web production thật với asset đúng SHA‑256 bản phát hành. Badge Đã kết nối hiển thị đồng thời WebSocket nhận sequence 557–559 từ cùng epoch 60. Kiểm REST cuối thấy `ONLINE`, mẫu tại 16:38:11 UTC và Supabase chứa ba mốc mới cách khoảng 10 giây. EMQX vẫn connected.

Sau khi chủ thiết bị đăng nhập lại, Android hiển thị Đã kết nối qua ba lần quan sát từ 16:42:49 đến 16:42:56 UTC. Cửa sổ UI chỉ hiển thị một giá trị nhãn Cập nhật ở độ phân giải giao diện. Các frame độc lập đến từ phép đo WebSocket, và không suy ra cadence riêng của UI Android từ badge.

Worker và Firebase Hosting giữ bản production hiện có. Kiểm ACK chỉ áp dụng khi có sự kiện phù hợp trên thiết bị thật; phiên này không kích hoạt ca an toàn để tạo event. COM7 chưa mở nên không có trace watchdog/Serial độc lập; boot epoch ổn định xác nhận các frame đã thu thuộc cùng một epoch.
