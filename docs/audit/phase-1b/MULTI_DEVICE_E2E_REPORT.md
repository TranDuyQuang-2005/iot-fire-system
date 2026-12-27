# Multi-device end-to-end

Input lấy telemetry và event mẫu từ trace firmware Phase 1A. Driver giữ payload nguồn khi phù hợp, cấp device/boot/seq riêng và ghép thành burst đồng hồ stage. Aedes broker thật tại loopback, ASP.NET thật, PostgreSQL embedded và SignalR thật. Angular chạy trọn luồng trong một ca browser; không dùng Angular để sinh tất cả phiên đo tải.

Kết quả ghi chính xác 1512 telemetry được nhận bởi subscriber đúng tenant và 252 event unique trong tám lượt. Mỗi lượt có một event gửi lại và được ACK lần hai, số event storage giữ nguyên. Kiểm SCOPED read, ACK đúng cặp device/event, duplicate/out-of-order, legacy upgrade, command đến sai device và trạng thái terminal. Kiểm fault sau tải dùng command gửi qua broker, gọi native Twin host, nhận APPLIED và xác minh fan logic.

Broker restart và reconnect nhóm năm thiết bị mất 286.47 ms đến khi có đủ realtime telemetry. Restart PostgreSQL và backend mất 5463.42 ms gồm khởi động HTTP, kết nối hub và xác minh cập nhật sau restart. Chưa có nhiều broker, WAN, TLS, thử mất quyền giữa phiên hay đối chiếu Worker đồng ingest.
