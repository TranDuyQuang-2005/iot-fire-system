# An Tâm · Kiểm tra production từ f4afc03

## Supabase

- Credential PostgreSQL lưu DPAPI giải mã được dưới tài khoản Windows hiện tại. Username đúng phương thức Shared Pooler và trường mật khẩu không chứa xuống dòng, khoảng trắng ngoài hoặc URI.
- Session pooler cổng 5432 tiếp tục trả lỗi xác thực qua TLS verify-full hơn 20 phút sau lần lưu lại credential. SQL Editor xác nhận role `postgres` có LOGIN và thời hạn còn hiệu lực. Máy không có tuyến IPv6 mặc định cho endpoint trực tiếp, nên chưa xác định được mật khẩu bị từ chối phía Postgres hay trạng thái xác thực của Supavisor còn khác biệt. [Tài liệu xử lý cache Supavisor](https://supabase.com/kb/troubleshooting/supavisor-error-password-authentication-failed-after-password-rotation)
- Đã mở hộp thoại Windows để nhận token ngắn hạn riêng dự án Iots với quyền Database Read and write. Dùng Management API để xin role CLI chỉ đọc và chạy `pg_dump` qua TLS verify-full vào kho DPAPI. Công cụ xác minh role hiệu lực và chế độ chỉ đọc trước dump. Chờ ủy quyền tại máy. [Supabase Management API](https://supabase.com/docs/reference/api/v1-create-login-role)
- Đã diễn tập SQL của hai migration V3 trên PostgreSQL 17.12 cô lập từ bản dump fixture DPAPI, khôi phục 10 bảng. SQL có điều kiện bỏ qua migration đã áp dụng, thời gian chờ khóa giới hạn và xác minh cả hai migration, unique index dedup, hai chữ ký RPC cùng bảng watermark trước commit. SHA‑256 SQL `4bce59f3f264a720ae21b68171170b8925cb3586a0254953cdcebfa86947bb4f`. Backup/restore dữ liệu thật và migration production vẫn chờ xác thực.

## EMQX, Worker và Firebase Hosting

- EMQX production ghi nhận 0 phiên. Dashboard có ba rule enabled cho telemetry, event và command-response, với ba HTTP action báo Available. Rule telemetry có 3.957 lần match, 3.807 action success và 150 action failed tích lũy. Tốc độ hiện tại và trong 5 phút gần nhất bằng 0.
- Supabase Data API trả HTTP 200 cho bản ghi thiết bị và telemetry của ESP32_001. Mốc telemetry mới nhất truy vấn được là 2026-12-09 17:11:25.263 UTC. Chưa có telemetry mới, webhook mới hoặc ACK sự kiện thật trong phiên. Kế thừa ACL từ f4afc03.
- Worker và Firebase Hosting chờ backup/restore và migration production cùng các kiểm tra tích hợp cần thiết. Giữ các mốc rollback đã ghi trong manifest f4afc03.

## ESP32 và Android

- Xác nhận COM7 qua nhận diện CP210x của Windows. Chủ dự án muốn giữ nguyên cụm thiết bị. Chờ xác minh cách ly tải thật thông qua điểm ngắt nguồn tải sẵn có, nếu có. Trạng thái OFF báo bằng phần mềm chưa xác nhận được cách ly điện. Chưa reset, vào ROM, đọc partition live hoặc flash.
- Đã kiểm lại backup flash DPAPI 4.194.304 byte, SHA‑256 `cd6c2581d0dc68ebfb41db1920d09643dfb4608974aff0fea71e8c3f0f34651e`. Sau khi cách ly được xác nhận, dùng layout live và backup mới của bo trước thao tác ghi.
- Firmware production DPAPI giải mã được và SHA‑256 image khớp `8cc39923ab630a723a31402c72609608c36f8e79a087e70fce73dd618ffc26d1`. Kích thước 1.300.032 byte, còn 10.688 byte trong slot 1.310.720 byte.
- HW-01–06, provisioning thực tế, reconnect, watchdog dưới tải và cả chuỗi realtime vẫn chờ nghiệm thu. APK đã ký 1.3.0 (6) khớp SHA‑256 trong manifest. Mã firmware, Arduino và client không có thay đổi so với f4afc03.
