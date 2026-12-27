# F11 · RESET có xác minh hiện trường

V3 giữ RESET thủ công, ADMIN và xác nhận hiện trường. Trình duyệt hồi quy xác nhận cancel không phát POST, confirm gửi `verifiedOnSite=true`. Stage xác nhận Operator không dùng được RESET tier ADMIN, còn mất quyền tenant trả về lỗi truy cập. Firmware host Phase 0C kế thừa kiểm gas, smoke, flame, DHT lỗi/cũ, expiry, duplicate và race khi tái cháy.

Quy trình trên Android và ESP32, bằng chứng người có thẩm quyền tại hiện trường và edge timing vẫn BLOCKED. Tách RESET, acknowledge cảnh báo và đã đọc thông báo.
