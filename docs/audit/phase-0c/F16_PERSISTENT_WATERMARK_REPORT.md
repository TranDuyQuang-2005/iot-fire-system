# F16 · Watermark telemetry bền vững

ASP.NET lưu `TelemetryWatermarks` theo DeviceCode và cập nhật CAS theo revision. So sánh epoch NVS, boot ID và sequence trước publish SignalR hoặc cập nhật state dùng để cấp lệnh. Một boot epoch mới được chấp nhận khi metadata phù hợp; mẫu hoặc boot cũ bị loại dù receipt mới. Lần cập nhật watermark không phụ thuộc kỳ lưu reading. Command terminal Phase 0B được giữ và kiểm lại bằng ACK muộn sau TIMEOUT.

Firmware Phase 0B có boot ID, sequence và thời điểm bắt đầu boot thì cần bằng chứng thứ tự boot; khi chỉ có firmware legacy thiếu metadata, dữ liệu được xem là arrival-order và chỉ trong phạm vi thiết bị chưa thiết lập ordered watermark. Khi đã chuyển sang ordered, downgrade không được dùng để chạy state ngược. Device code trên MQTT topic và payload phải khớp.

Worker so sánh trong Durable Object, độc lập ASP.NET chạy trên PostgreSQL hoặc SQL Server. I03/I10/I11/I12/I13 kiểm duplicate, stale, restart, boot ID/epoch và dữ liệu xen kẽ từ thiết bị v3/legacy. PostgreSQL integration chạy migration trên instance tạm riêng. SQL Server có EF migration và model, chưa áp dụng lên instance thử. Đồng bộ cùng thiết bị qua hai đường ingress đồng thời chưa nghiệm thu. Sau xóa NVS hoặc đổi bo, provisioning cần cấp lại identity hoặc đặt epoch/watermark có kiểm soát.
