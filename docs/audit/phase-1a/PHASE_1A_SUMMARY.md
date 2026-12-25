# Phase 1A · Digital Twin và Multi-device

Nhánh `feature/an-tam-digital-twin` sử dụng mã Phase 0C `e64d87d612f28992e25975fb9043c7719c431e71`. Twin chạy trực tiếp firmware C++ qua host, đưa input định thời vào cảm biến/transport giả và xuất timeline. Trace mang rule fingerprint `a6a32099078e96abe900bdb9616d73130639134908948dd121c8dce21af26e02` và nguồn `SIMULATED`.

Kiểm được cả bảy state, cutoff/offline, journal qua reboot, RESET hợp lệ và sai, DHT lỗi/cũ và từ chối định danh thực. 5 nhóm kiểm Twin đạt. Bốn mẫu của kịch bản đối chiếu khớp state, mốc và output giữa host trực tiếp và adapter. Prototype SQLite chạy 1/5/20/100 thiết bị, kiểm scope tenant, reconnect, duplicate sau restart và ACK terminal. Tại 100 thiết bị đạt 600 telemetry và 400 event duy nhất, không mất ngoài dự kiến.

Tích hợp mạng thực, timing vật lý và 100 ESP32 thuộc nghiệm thu tiếp theo. Dữ liệu xuất phục vụ chuẩn bị dataset và chưa được dùng huấn luyện.
