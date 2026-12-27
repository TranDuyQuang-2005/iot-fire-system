# Kiến trúc Digital Twin

`tools/digital-twin/twin.py` đọc kịch bản, kiểm namespace, duy trì input bị kẹt và tách các đoạn reboot. `tools/firmware-replay/twin_host.cpp` compile cùng `firmware/src/main.cpp`, thay GPIO, DHT, clock, Wi-Fi, MQTT, FreeRTOS queues và Preferences bằng stubs. Host gọi hàm sản phẩm theo lịch local tick và chuyển ảnh NVS đã commit giữa các đoạn reboot.

Adapter chuyển bản ghi sang `sim/device/<SIM-id>/<channel>`, gắn nguồn, state trước/sau, guard, timer, actuator bit, event ID và wire payload. Nhãn chuyển lấy từ Baseline V2 và đường phục hồi fence V3 T034. Nếu nhiều rule ứng viên hoặc không có chuyển state, nhãn có thể trống. Fingerprint gồm main, config, types và durable_store theo thứ tự định trước.

Mô phỏng chạy xác định theo dữ liệu đầu vào; Twin không mở kết nối đến hệ thống thực. Power loss là restart logic với NVS đã commit; lỗi ghi mô phỏng qua `storageFault`. Task scheduling và NVS vật lý cần bàn thử riêng.
