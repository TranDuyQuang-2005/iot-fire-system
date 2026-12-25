# Bảo mật và xử lý credentials

ACL fixture thử Aedes loopback với hai định danh thiết bị, một backend và một actor ngoài scope. Test xác nhận event ACK chỉ đến thiết bị hợp lệ, cross-device và wildcard trái quyền bị từ chối. Loopback API kiểm endpoint RESET 401/403, thiết bị không tồn tại 404, attestation thiếu/false 409. Worker kiểm quyền trong code và các suite hiện có. ACL broker triển khai cần được đối chiếu trên broker staging có TLS và device principal.

Hồ sơ Phase 0B nêu rủi ro credentials đã xuất hiện trong log trước đây. Gói bàn giao chỉ chứa các dòng kiểm thử, tóm tắt build và trace mô phỏng đã chọn. Giá trị xác thực không nằm trong hồ sơ. Nếu xác định log cũ đã lưu thông hoặc bị chia sẻ, inventory principal bị ảnh hưởng, giới hạn quyền và scope, tạo bí mật thay thế trong secret store, đổi client được cấp quyền và thu hồi bí mật cũ theo cửa sổ do chủ hệ thống phê duyệt. Bật chính sách che giá trị và giới hạn truy cập log.

Triển khai phải tách principal firmware, ingest, dashboard và simulation. Backend tài khoản dịch vụ có quyền publish command/ACK được phân scope. Chưa chuyển hệ thống một thiết bị thành multi-tenant production. Không thay quyền hoặc bí mật production trong Phase 0C.
