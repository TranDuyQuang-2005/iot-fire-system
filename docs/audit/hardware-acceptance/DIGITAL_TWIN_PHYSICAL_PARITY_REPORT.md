# Digital Twin · Đối chiếu vật lý

Mã điều khiển V3 đồng nhất giữa sketch và PlatformIO. Host Twin được build từ bản nguồn đã nạp, sau đó phát lại input của trace MQTT thông thường. Khớp 15/15 mẫu về state, mode, cờ output, chất lượng DHT và cờ Flame. So hash nguồn và binary trong `evidence/TWIN_NORMAL_PARITY_METRICS.json` và `evidence/ARTIFACTS.json`. Cửa sổ này có 0 lần chuyển state trên bo. Phép so không cung cấp kết quả cho độ trễ vật lý, coverage rule, RESET, cutoff hoặc event replay.
