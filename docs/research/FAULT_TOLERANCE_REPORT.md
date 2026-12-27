# Kết quả kiến trúc chịu lỗi

12 workload nhân ba chính sách trong harness xác định. Send once mô phỏng truyền một lần. Retry không dedupe dùng hàng đợi bay hơi và backend chấp nhận trùng. Durable idempotent giữ hàng đợi qua reboot, ghi theo logical ID và gửi ACK sau commit. Đây là các đối chứng thành phần, chưa tái tạo toàn bộ stack Git lịch sử.

- MQTT disconnect mô phỏng. Send once mất 6/33, durable 0/33. P95 đến commit cho sự kiện được giao tương ứng 1 và 23,4 tick. Những sự kiện đã mất không góp vào phân vị.
- Backend restart. Send once mất 4/33, durable 0/33.
- Lost ACK. Retry không dedupe có 15 commit trùng, durable có 0. Cả hai ACK 33/33, send once ACK 21/33.
- Storage pressure. Durable giữ 40/95 sự kiện, drop 55 vì queue đầy, P95 134,1 tick ở nhóm được ghi. Kích thước hàng đợi tính bằng giả định 128 byte/bản ghi. Kết quả chưa định lượng khả năng NVS thật.
- 20 thiết bị mô phỏng có 660 logical event được durable ghi và ACK. Các quy mô 1/5/20/100 trước đó được kế thừa ở ngữ cảnh khác.
- Watermark bền khớp quyết định mong đợi 10/10 và loại 4 bản không hợp lệ. Arrival order khớp 6/10 và chấp nhận cả 4 bản không hợp lệ. Mô hình thứ tự dùng fixture địa phương, không chạy đối với dịch vụ thật.

CSV chi tiết báo P50/P95/P99, recovery theo anchor của workload, attempts, CPU và allocation peak Python. Các mốc commit chỉ tính sự kiện chuyển thành công. F11 command consistency kế thừa từ [hồ sơ F11](../audit/hardware-acceptance/F11_ACCEPTANCE_REPORT.md), F16 thực từ [hồ sơ F16](../audit/hardware-acceptance/F16_STAGING_REPORT.md). Chính sách F05 overflow chưa được lựa chọn lại.
