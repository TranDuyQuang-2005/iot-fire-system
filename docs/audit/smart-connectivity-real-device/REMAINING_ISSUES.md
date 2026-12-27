# Các hạng mục còn mở

Cập nhật gần nhất nằm trong [nghiệm thu lại quét Wi‑Fi và FCM](FINAL_FIX_FCM_ACCEPTANCE.md). Đợt mới xác nhận 0/4 lượt scan đạt, GATT offline mở được tới lời nhắc OLED và hai request FCM được chấp nhận nhưng chưa thấy receipt ở điện thoại.

- **Quét Wi‑Fi trên bo.** Bản đang chạy thất bại. Ứng viên sửa đã build và kiểm soát kích thước/hash. Cần xác minh an toàn tải, backup và cập nhật app slot có kiểm soát trước khi kiểm lại quét BLE/SoftAP trên thiết bị.
- **SoftAP/Captive Portal.** Chưa có cách kiểm soát toàn bộ các AP đã lưu mà giữ chắc khả năng quay về production. Không xóa dữ liệu hoặc tự tắt router ngoài phạm vi.
- **Hồ sơ và độ bền.** Chưa thử sai mật khẩu Wi‑Fi, mức ưu tiên thủ công, hồ sơ thứ sáu, xóa hồ sơ thử hoặc mất nguồn lúc ghi. Hồ sơ B được giữ đúng yêu cầu sau khi chủ thiết bị xác nhận A.
- **FCM.** Transport được FCM chấp nhận, chưa quan sát delivery trên Android. Chưa đủ bằng chứng cho foreground, khóa màn hình, background delivery, vuốt đóng, Force Stop, recovery Internet, deep-link, rung/âm thanh hoặc dedupe. Cần test staging hoặc một phép thử có phạm vi nhận rõ được duyệt tiếp.
- **MQ‑2, watchdog và phần cứng.** Chưa có DO đồng thời, điện áp AO, xác minh an toàn lúc reset, trace watchdog hoặc phép đo GPIO/relay. Giá trị AO đầu thang không chứng minh chất lượng phát hiện.
- **BLE.** Android offline quét thấy ESP32 nhưng lượt mở phiên GATT báo gián đoạn. Chưa tái hiện có đủ trace để xác định nguyên nhân. Timeout/cooldown và thời gian nhập mã đúng chưa đo bằng ca kiểm soát có timestamp riêng. Hardware Rule V3 khi đang provisioning chỉ có cờ logic, chưa có phép đo relay vật lý.
