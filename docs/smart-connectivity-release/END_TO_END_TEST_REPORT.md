# End-to-end

Luồng điện thoại → BLE/SoftAP → ESP32 → MQTT/TLS → EMQX → Worker → Supabase → Web/Android chưa được chạy trên production. Kế thừa dữ liệu telemetry cuối của ESP32_001 theo Production Release Final là 09/12/2026 17:11:25 UTC. GET API quản trị EMQX hiện xác nhận 0 phiên và không thấy target client.

Digital Twin đã có replay/đối chiếu trước đó. Phiên này dùng profile tests mô phỏng thứ tự thử mạng, giới hạn và thất bại; chưa có model RF/BLE mới hay parity chuyển trạng thái vật lý. Hybrid multi-device, tải Angular dưới telemetry thật, mất điện và áp lực NVS vẫn mở. Dữ liệu AN_TAM_REAL đã có từ phiên trước được giữ theo provenance. Chưa thêm nhãn cháy hoặc đánh giá Phase 2B.
