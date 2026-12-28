# HW-01–06

| ID | Bằng chứng kế thừa và mới | Phạm vi còn chờ |
|---|---|---|
| HW-01 | Cờ Flame false ở cửa sổ Phase 9; Twin kiểm ánh xạ logic | BLOCKED đo độ trễ cảm biến thật và ngưỡng kích thích an toàn |
| HW-02 | Cả ba output flags OFF; cutoff 30.000 ms ở host | BLOCKED đo GPIO, relay, cutoff dưới fixture an toàn |
| HW-03 | CP210x COM7 nhận dạng thụ động | BLOCKED xác minh mức khi reset/ROM boot và cơ chế khóa tải độc lập |
| HW-04 | PASS_REAL cho lần B → A và MQTT reconnect trước. Phiên này online theo broker/WS/DB | PARTIAL về recovery vật lý có đo jitter, không lặp A/B hoặc ép mất mạng |
| HW-05 | Host test reboot, commit và ACK. Cửa sổ này không có event nguồn mới để đối chiếu ACK | BLOCKED mất nguồn ngoài bench và trace durable outbox thật |
| HW-06 | Policy hiện hành giữ nguyên, có số đo áp lực queue mô phỏng | BLOCKED cấp phát NVS, tail latency erase/commit và thử overflow thật |

PHYSICAL parity của relay, reset, cutoff, NVS tiếp tục chưa có dữ liệu. Chỉ mở bench mới khi có điểm cô lập hoặc interlock bảo vệ bơm, quạt, còi, sơ đồ hoặc phép đo xác nhận và người dùng chấp thuận. [Registry phần cứng](../../audit/hardware-acceptance/TEST_REGISTRY.csv)
