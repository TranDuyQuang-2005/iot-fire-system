# Xác minh firmware runtime

| Lớp bằng chứng | Kết quả |
|---|---|
| Main lúc bắt đầu | 25697c8f37d4cee4b1452e12bd626fb434e38603 |
| Source PlatformIO và Arduino | Cả hai cây có active scan 120 ms/kênh tại mốc source. PlatformIO pin espressif32 6.12.0, Arduino core 2.0.17, NimBLE-Arduino 2.5.2. |
| Ứng viên production đã lưu | ed5ffe0, image 1.300.032 byte, SHA-256 bắt đầu 8cc39923ab63. Lịch sử manifest đánh dấu chưa flash ở đợt build đó. |
| Bản archive có sửa scan | Ảnh PlatformIO làm việc bắt đầu 14842f45e0402 và ứng viên DPAPI 237baede2b8ec. ELF của chúng có tham số 120. Hai ảnh khác checksum. |
| Upload và verify | Log staging từ trước ghi app0 và watchdog fix nhưng thuộc các image staging khác. Chủ thiết bị báo đã tự nạp bản sửa scan trong đợt cũ; chưa có log verify ghép được với một SHA-256. |
| Phân vùng đã đối chiếu lịch sử | Flash 4 MiB, app0/app1 1.310.720 byte mỗi slot, NVS 20.480 byte ở 0x9000, otadata ở 0xe000. Slot live cần xác nhận ở bàn thử phù hợp. |
| Bo đang chạy | COM7 được Windows nhận dạng. Telemetry, BLE và SoftAP chứng minh nhóm tính năng Smart Connectivity. Phiên bản binary và sự hiện diện runtime của 120 ms/kênh vẫn **UNVERIFIED**. |

Ứng viên Phase 10 đặt build ID vào phản hồi state đã xác thực. Build ID của fixture sẽ dùng để đối chiếu nguồn, artifact và thời điểm nạp trong đợt đủ điều kiện. Fixture cục bộ không tự xác định ảnh đang chạy trên ESP32. [Manifest](../../smart-connectivity-release/RELEASE_MANIFEST.json) · [Lịch sử nạp](../../smart-connectivity-release/FIRMWARE_HISTORY_AND_PRODUCTION_ACCEPTANCE.md) · [Hai ảnh scan](../../audit/smart-connectivity-real-device/FINAL_FIX_FCM_ACCEPTANCE.md)

## Artefact fixture Phase 10

Fixture PlatformIO a5c3e1f · 1.298.736 byte, trống 8.192 byte sau căn sector trong slot lịch sử. SHA-256 d79f5190521374cf024b07b5f7e6354db2d18a86de668d0ef561c302d8e9bcf0.

Chỉ dùng phép build để xác minh khả năng biên dịch và dung lượng. Tệp sử dụng broker fixture.invalid. ELF, BIN và layout có mã băm trong manifest bàn giao. Khi đủ điều kiện phát hành, đối chiếu slot live, bảo toàn NVS/otadata, chuẩn bị ảnh rollback đã xác minh, rồi kiểm đọc lại và telemetry mới ở chính bo.
