# Đóng góp và kết quả âm

**Hybrid AI**. Thiết lập một phân bậc theo đầu vào thực sự thu được, từ full lab tới T/RH và native, với policy nhận trễ theo age và mask. Bằng chứng trễ 100% coverage và 4/4 fire đi kèm một false alarm trên ba nuisance. Lỗi burst vẫn làm toàn bộ abstain. Điểm sạch giảm so Phase 7. Ablation PM vẫn cho thấy mất thông tin và chưa có căn cứ tương đương với khí/Flame sẵn có.

**Kiến trúc chịu lỗi**. Nối ledger ACK, dedup, watermark và cửa sổ freshness với metric quyết định trên cùng workload. Thấy thêm commit lịch sử không bảo đảm thêm thông tin live. Ngắt 60 giây cho 316 commit trước deadline với FIFO so 295 của send-once, mà không có frame mới đủ chuẩn.

**Digital Twin**. Xác minh adapter advisory mới với trace C++ host bất biến và một ca DHT stale/WAN mô phỏng. Cơ chế sidecar giữ không đổi Rule V3, state, outputs, cutoff và guard RESET trong bằng chứng existing/new. Physical validation tiếp tục ngoài phạm vi. Không có tuyên bố phát hiện sớm hay test blind mới.
