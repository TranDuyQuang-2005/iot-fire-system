# Theo dõi ổn định production

**OBSERVATION_PENDING.** Cửa sổ bắt đầu **2026-12-29 21:35:40 UTC**. Mốc đủ 48 giờ là **2026-12-31 21:35:40 UTC**. Mốc 72 giờ là **2027-01-01 21:35:40 UTC**. Giờ Việt Nam lần lượt là 04:35:40 ngày 30/12, 01/01 và 02/01.

| Chỉ số | Kết quả mở cửa sổ | Nguồn | Giới hạn |
|---|---|---|---|
| Firmware | af01c21 | Phase 10 readback và xác thực BLE | Không reset trong Phase 11 |
| EMQX và TLS | 1 phiên, TLS được xác minh | Probe chỉ đọc | Điểm quan sát |
| Worker và Hosting | HTTP 200, main-Q4UV3CQ7.js | Probe và SHA‑256 | Không suy ra uptime 48 giờ |
| Telemetry | Mẫu mới nhất khoảng 1,2 s so với Date Supabase | Bảng SensorReadings | Phụ thuộc chọn mẫu của Worker |
| WebSocket và sequence | Phase 10 có HTTP 101 và sequence 454–461 tăng. Android Phase 11 hiển thị thời gian cập nhật tiến | Snapshot, bằng chứng kế thừa và ảnh Android | Không truy xuất lịch sử sequence từ bảng SensorReadings |
| Watermark | Runtime Worker kiểm boot/sequence, DO không có endpoint đọc công khai | Source và WebSocket giới hạn | HTTP 403 ở ledger cũ không kết luận lỗi DO |
| Wi-Fi | A là mạng chính theo checkpoint Phase 10, B dự phòng | OLED/Android và chủ ở Phase 10 | Không suy từ HTTP 200 ra SSID runtime |
| Khoảng record, events, jitter | Xem CSV và snapshot JSON tương ứng thời điểm chốt | Supabase | Không phải độ trễ mạng đo tại nguồn |

Công cụ chỉ đọc [observe_stability.mjs](../../../tools/research/phase11/observe_stability.mjs) dùng cửa sổ UTC cố định và keyset pagination trên đúng một thiết bị. Mỗi lần chốt lấy mẫu tối thiểu `Id, ReceivedAt, UptimeMs` và hai loại event kết nối. Không có truy vấn dày đặc hoặc dịch vụ nền cloud. Mốc tự chạy cục bộ nằm trong manifest riêng cùng hướng dẫn tiếp tục, nếu máy chưa chạy thì chạy bằng cửa sổ lưu từ `evidence/observation-window.json`.

Firmware publish mục tiêu 2 s. Worker persist mục tiêu khoảng 10 s, thêm transition/critical. Dùng P50/P95/max khoảng giữa các record, khoảng vượt 25 s và biên cửa sổ tách riêng. Jitter là P95 độ lệch tuyệt đối khỏi median khoảng record dương đến 25 s. Số mốc ONLINE/OFFLINE và cặp suốt cửa sổ chỉ đo góc nhìn backend. Timestamp trùng/không hợp lệ và giảm uptime được ghi; giảm uptime chưa đủ xác định watchdog. Khoảng thời gian không có bản ghi cần thêm chứng cứ để phân loại mất điện, ngắt có chủ đích, mất mạng thiết bị hay outage dịch vụ. Không tính tỷ lệ mất gói khi thiếu mẫu số kỳ vọng.
