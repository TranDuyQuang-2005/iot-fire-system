# Mục còn mở

- **Độc lập.** Mới có một lượt thử khí xác nhận, 0 onset cháy độc lập, không có các ca negative exposure đã xác minh. Chưa train supervised gas/fire hoặc công bố lead time.
- **Chất lượng MQ‑2.** Giá trị biến thiên có bằng chứng trong một lượt. Chưa biết hiệu chuẩn, cơ chế đầu thang kéo dài và khác biệt giữa phiên, vật liệu và môi trường. Không cần tạo thêm khí hoặc khói để hoàn thành Phase 6A.
- **Timestamp và permission.** SensorReadings thiếu boot/source time/sequence/DO theo từng frame. TelemetryWatermarks trả 403. Không suy ra các trường đó hoặc thay ACL.
- **Khoảng trống.** Snapshot chỉ đại diện hàng còn lưu và đọc được. Chưa có bằng chứng để tách nguyên nhân giữa retention và không phát sinh bản ghi.
- **Twin và hệ thống.** Replay chỉ đo logic host. Firmware version của các bản ghi cũ và clock vật lý chưa xác minh. HW‑01–06 và lựa chọn F05 vẫn giữ trạng thái Phase 5.
- **Đối chiếu lịch sử.** Các cụm gas/smoke khác và ca FIRE chưa có xác nhận từ người dùng. Có thể đối chiếu lịch đã có bằng bảng UTC cục bộ, không yêu cầu thực hiện lại hiện tượng.
