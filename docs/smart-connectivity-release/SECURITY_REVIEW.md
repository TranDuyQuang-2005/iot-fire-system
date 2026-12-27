# Kiểm tra bảo mật

BLE discovery cho phép yêu cầu một cửa sổ ngắn, không cấp quyền cấu hình. Phiên dùng PoP 96 bit ngẫu nhiên trên OLED và ESP-IDF protocomm Security 1. GATT từ chối quyền ngoài cửa sổ, áp dụng budget handshake và lỗi PoP, rồi ngắt phiên khi đóng. Client kiểm phiên bản, cấu trúc và trạng thái handshake. Portal chỉ tiếp nhận qua interface SoftAP và mã OLED, giới hạn một chủ phiên và ngân sách xác thực. Không có mật khẩu mặc định chung.

Khi mất Wi-Fi, việc tự mở phiên còn phụ thuộc cờ an toàn, OLED và cooldown. Mật khẩu Wi-Fi không đi qua Cloudflare, Supabase hoặc telemetry. Hồ sơ vẫn nằm trong namespace riêng trên NVS hiện có. Không bật eFuse/Flash Encryption. Kiểm thử RF replay, giới hạn thời gian thật và log runtime vẫn mở.

Credential đã lưu và đã thay thế an toàn trong DPAPI; Session pooler trả lỗi xác thực khi kiểm TLS verify-full. Đã đối chiếu host và username từ Connect. Máy hiện không có route IPv6 mặc định để kiểm đầu nối trực tiếp. Worker dùng Supabase Data API qua khóa server-side riêng. Cấu hình ASP.NET có hỗ trợ kết nối trực tiếp; chưa xác minh instance ASP.NET nào đang dùng mật khẩu cũ.
