# Nghiệm thu phần cứng HW-01–06

| ID | Đã xác nhận | Còn thiếu và phương tiện đo | Trạng thái |
|---|---|---|---|
| HW‑01 | Replay luồng Flame | Nguồn tín hiệu thử không dùng cháy thật hoặc khí nguy hiểm, trigger có mốc và logic analyzer hoặc oscilloscope; đo cảm biến đến GPIO/đầu ra | BLOCKED |
| HW‑02 | Cutoff 30.000 ms trên clock ảo | Cách ly bơm, quạt và còi, tải mô phỏng và đo đồng thời GPIO với tiếp điểm relay | BLOCKED |
| HW‑03 | Nạp COM7, readback và xác nhận ba tải cách ly ở Phase 10 | Máy hiện sóng/logic analyzer ghi mức điện từ reset qua ROM và boot bằng cùng trigger. Phải xác minh điều kiện bàn thử hiện tại | BLOCKED |
| HW‑04 | Chủ xác nhận tự chuyển Wi-Fi và khôi phục MQTT | Độ trễ association, DHCP, MQTT và jitter từng lượt chưa đo. Phase 11B có thể cho khoảng mẫu và độ dài sự kiện backend nếu trùng cửa sổ | PASS_OWNER_CONFIRMED cho hành vi |
| HW‑05 | Host giữ logical ID, retry và dedup/ACK | Bàn thử mất nguồn có cách ly, nguồn DC có điều khiển và backend staging, đối chiếu event ID trước khi mất nguồn và sau khi hồi | BLOCKED |
| HW‑06 | Benchmark FIFO, static và adaptive reserve trên host | Timing NVS write/commit/erase, pressure, overflow và recovery trên thiết bị cô lập với storage test riêng | BLOCKED |

Phase 11 chưa có thông tin xác minh thiết bị đo và điều kiện cách ly cho lượt mới. Giữ nguyên cutoff, FIFO production, mode và dữ liệu phục hồi. Cờ OFF từ firmware và kết quả Digital Twin thuộc phạm vi bằng chứng logic. [Hồ sơ phần cứng Phase 10](../phase-10/HARDWARE_ACCEPTANCE_REPORT.md)
