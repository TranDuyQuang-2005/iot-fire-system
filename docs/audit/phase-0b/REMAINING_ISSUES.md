# Phase 0B · Việc còn mở

- **F02 · POLICY_APPROVAL_REQUIRED.** Giữ cutoff bơm 30 s, có tín hiệu quan sát mới. Cần phê duyệt riêng nếu muốn thay chính sách và thử trên bo.
- **F05 · BLOCKED.** FIFO RAM 32 entry. Khi đầy bỏ entry mới, đếm droppedEvents. ESP32 reboot/mất nguồn làm mất entry chưa ACK. Đã kiểm retry, ACK sau lưu và backend restart. Cần xác minh ACL MQTT event-ack và thứ tự nâng cấp backend trước firmware. Lưu bền trên bo là hạng mục riêng.
- **F11 · POLICY_APPROVAL_REQUIRED.** Reset bảo thủ với lửa, khí, DHT hợp lệ và mẫu mới. Tiêu chí nhiệt sau cháy chưa duyệt, 32/30 °C chỉ cho làm mát.
- **F16 · UNVERIFIED.** Terminal command, sequence và boot của runtime qua hồi quy. ASP.NET watermark trong RAM, thời gian nguồn chỉ chặn gói đã quá cũ sau restart. Firmware legacy thiếu boot/sequence nên không suy được thứ tự nguồn.
- **Bench.** Chưa flash/chạy trên ESP32 thật. Cần đối chiếu GPIO, relay, thời gian lấy mẫu dưới tải I/O và khi mất điện. MQ-2 và flame không có feedback phần cứng để tự phát hiện tín hiệu kẹt chắc chắn.
- **Android và DB.** Native WebView, FCM foreground/background thật và SQL Server migration runtime chưa kiểm chứng. DB PostgreSQL dành riêng cho test đã chạy migrations/RPC.
- **Secrets.** Audit trước có giá trị xác thực Wi-Fi/MQTT xuất hiện trong tool log. Phase 0B bỏ log tên Wi-Fi và raw command trong firmware, lọc hồ sơ, không đổi credential hay quyền production.

## P2/P3 gốc giữ nguyên danh mục

Display stale và kết nối chỉ xử lý phần phụ thuộc F04/F08/F12/F16. Các mục bên dưới vẫn cần theo dõi theo phạm vi audit gốc.

- F17 P2 · Offline sweep phụ thuộc broker và dữ liệu DB
- F18 P2 · Alert, toast, đã đọc và acknowledge có định danh khác nhau
- F19 P2 · Worker có thể mất broadcast khi DB lỗi
- F20 P2 · Worker có khác biệt phản hồi timeout và giới hạn FCM
- F21 P2 · Web/Android SignalR và Worker WebSocket không tương thích
- F22 P2 · Chưa có bằng chứng kiểm thử tự động firmware hoặc native tích hợp
- F23 P2 · Cấu hình vận chuyển của hai build không đồng nhất từng byte
- F24 P2 · Giá trị xác thực cục bộ cần kiểm soát
- F25 P2 · Web có thể gắn nhãn live cho mẫu cũ và suy FIRE từ event
- F26 P3 · TEMP_DANGER tồn tại trong cấu hình và tài liệu nhưng không áp dụng
- F27 P3 · Chỉ có pin cho hai LED và thiết bị hiện tại
- F28 P3 · Từ SUPPRESSING không có nhánh FIRE và FIRE có thể đi thẳng POST_FIRE
