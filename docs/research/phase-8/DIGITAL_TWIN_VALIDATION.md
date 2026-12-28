# Digital Twin Phase 8

Dùng binary host Phase 6C đã xác nhận SHA‑256 và hash nguồn firmware. Ca mới mô phỏng pause DHT, mất truyền tải, tiếp tục sampling và hồi phục Wi‑Fi. C++ host tạo chín frame ở cùng trace qua hai lần chạy. Có quan sát DHT stale và ngõ bơm ảo không bật. Native advisory được tạo riêng cho đầu vào thiếu và tín hiệu cảm biến; trace control không đổi hash khi nối sidecar.

Hai trace Phase 5 về cutoff và RESET được kế thừa. Chạy adapter mới trên 50 frame gốc với ba đầu vào advisory, tổng 150 tổ hợp kiểm tra bất biến. Không lặp lại toàn bộ bộ test vật lý. Virtual simulation và host parity chỉ xác minh đường code/clock ảo trong fixture. Physical parity và HW‑01–06 giữ BLOCKED. [Safety](SAFETY_INVARIANT_REPORT.md)
