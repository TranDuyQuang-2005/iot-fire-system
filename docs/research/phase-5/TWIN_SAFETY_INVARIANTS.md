# Đối chiếu bất biến Rule V3 trên C++ host

Dùng binary host đã xác minh trong bàn giao Phase 3 và cùng firmware source, hai fixture mới. Có 50 frame, tái lập checksum theo hai lần chạy. Bốn trạng thái tư vấn thử trên mỗi frame cho 200/200 đối chiếu giữ nguyên frame điều khiển gồm state, output, timer, guard và phản hồi command.

| Fixture | Bằng chứng host |
|---|---|
| Flame giữ, mất WAN, DHT không cập nhật và storage fault | Pump bật lúc 2.121 ms, tắt lúc 32.121 ms. Cutoff đúng 30.000 ms ở đồng hồ ảo, reason PUMP_MAX_RUNTIME. Flame vẫn xác nhận và pump giữ OFF các frame sau trong fixture. |
| RESET stale, unverified và verified | DHT age 9.060 ms khi ca stale được trả RESET_DHT_STALE. Khi đã có mẫu mới, yêu cầu chưa xác minh trả RESET_VERIFICATION_REQUIRED. Lệnh đã xác minh áp dụng ở mẫu môi trường tiếp theo, vào NORMAL lúc 24.531 ms và fan/pump/buzzer đều OFF. |

Projection đọc frame, không có đường gọi lại firmware/MQTT. Assertion riêng chứng minh các guard trong fixture; phép chiếu tư vấn giữ nguyên trace, không phải thí nghiệm patch runtime. `TWIN_COVERAGE_UPDATE.csv` ghi mục được quan sát trong Phase 5 và giữ coverage Phase 0–4 ở hồ sơ cũ. Bằng chứng host về GPIO, cutoff và RESET có điều kiện không thay bằng chứng vật lý. HW‑01–06 còn **BLOCKED**.
