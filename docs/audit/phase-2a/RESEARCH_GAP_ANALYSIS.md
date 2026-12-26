# Khoảng trống có thể kiểm chứng

**A · Chịu lỗi.** So firmware outbox + post-commit ACK với cấu hình replay không có journal trong harness biệt lập. Đếm event có ground truth ở đầu nguồn, event unique khi DB commit, duplicate lần thử, thời gian phục hồi và consistency command. Phân tầng theo loại lỗi. Bằng chứng hiện tại thuộc host và loopback; mất điện vật lý, wear và tải production còn thiếu.

**B · Twin firmware.** Phase 1A chứng minh adapter giữ hành vi ở bốn mốc host. Kiểm định tiếp theo dùng trace đồng bộ của một ESP32, cùng fixture, rule hash, GPIO logic và timestamp. So state agreement, transition agreement, cờ, jitter, rule coverage và lỗi tái hiện được. N=1 không định lượng biến thiên giữa bo.

**C · Hybrid AI.** Phần lớn nguồn hợp lệ thu được có nhãn occupancy hoặc gas, chưa có bộ ground truth độc lập cùng modality và môi trường An Tâm. Giả thuyết cần thử là risk score bổ sung tăng lead time ở cùng mức false alerts/giờ. Ước lượng bất định theo incident/device và giữ safety rule độc lập.
