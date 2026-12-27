# Checkpoint nghiệm thu ESP32

HW-01–06 BLOCKED do chưa có cổng COM nhận diện và chưa được cấp phép thao tác. Chưa ghi trace vật lý. Giữ các bước bench Phase 0C và chỉ thực hiện sau khi có sự chấp thuận rõ của chủ dự án.

`tools/phase-1b/capture.py` đọc CSV quan sát nhập sẵn và xuất JSON manifest với commit, board/fixture, toolchain, cấu hình môi trường, timestamp và SHA của binary/quan sát. Nó kiểm layer và timestamp đơn điệu theo lượt, không mở cổng serial và không đánh dấu vật lý PASS. Đã chạy với fixture tổng hợp. Dùng `tools/phase-1b/observations-template.csv`. Mỗi điểm quan sát gồm ca, lượt, layer, mốc monotonic µs và giá trị.

Checkpoint người vận hành gồm xác nhận model/driver, cắm USB và xác nhận COM, xác nhận tải thử và môi trường, duyệt firmware/hash nếu cần flash, rồi lưu trace. Ưu tiên ghi layer STIMULUS, RAW, CONFIRMED, STATE, LOGIC, GPIO và RELAY riêng. Lặp HW-01 lúc nhàn và tải mạng, HW-04 qua Wi-Fi/MQTT disconnect/reconnect, HW-05 theo event commit/ACK.
