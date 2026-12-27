# Bảo mật và cổng phát hành

- Chủ dự án đã xác nhận xoay vòng mật khẩu PostgreSQL. Mật khẩu mới chỉ nhập qua hộp thoại Windows và lưu DPAPI. Đã kiểm thử hai migration và logical restore trên PostgreSQL 17.12 với fixture cô lập. Credential DPAPI của mật khẩu mới chưa xuất hiện tại máy, nên chưa xác minh kết nối sau xoay vòng, chưa lấy backup production và chưa chạy migration live.
- SoftAP có mật khẩu WPA theo phiên và mã xác thực riêng, đều hiển thị trên OLED khi thiết lập. API chỉ mở qua interface AP, một máy trạm, giới hạn thời gian, payload và tập thao tác.
- BLE dùng vendor protocomm Security 1 với PoP ngẫu nhiên. APK kèm giấy phép của Espressif. Android khóa phiên bản bảo mật và xác thực handshake trước payload. Cần xác nhận các ca từ chối, mất kết nối và đồng tồn tại RF trên thiết bị thật.
- NVS Wi‑Fi tách namespace. Không thay cấu hình eFuse, Flash Encryption, MQTT hoặc actuator từ API thiết lập.
- EMQX không tắt xác thực/TLS. ACL chính xác, quyền publish ACK và chủ thể thiết bị chưa nghiệm thu. Chưa mở rộng wildcard.
- Khôi phục thử backup và xác minh không làm mất dữ liệu là điều kiện trước migration production.
