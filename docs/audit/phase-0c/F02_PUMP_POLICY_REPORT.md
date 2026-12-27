# F02 · Chính sách bơm

Ngân sách 30.000 ms bắt đầu tại cạnh output ON và giữ xuyên FIRE/SUPPRESSING. Cutoff khóa lần bật tiếp theo trong cùng sự cố; đẩy nguyên nhân `PUMP_MAX_RUNTIME` qua telemetry/event. Cảnh báo và giám sát tiếp tục theo rule cháy. Mã hạ tầng và dashboard hiển thị output firmware và lý do khóa riêng khỏi state.

Task lưu trữ xác nhận fence durable theo revision trước khi bật bơm. Khi NVS không xác nhận được fence, output bơm giữ OFF và firmware vẫn đánh giá cháy. Nếu reboot với fence đang mở, firmware phục hồi FIRE với `PUMP_REBOOT_HOLD` và output OFF. RESET đủ điều kiện giải phóng state và fence. Mất Wi-Fi không làm mất đồng hồ cutoff. Lệnh sai hoặc trùng vẫn đi qua khóa state và pump latch.

Bằng chứng host gồm 29.999/30.000 ms khi offline, đòi ghi fence trước khi bật, không rearm từ lệnh lặp, dừng sau reboot và kích hoạt với sự cố mới. I02 kiểm rule chặn lệnh gửi trong trạng thái nguy hiểm. Chromium kiểm thông tin cutoff và hiển thị invalid DHT.

Giới hạn 30 giây là chính sách nguyên mẫu đã duyệt. Output logic mô tả chân điều khiển dự kiến. Độ trễ GPIO, vận hành relay, lưu lượng nước và khả năng chữa cháy nằm ngoài kết quả này.
