# F05 · Durable Event Outbox trên ESP32

| Cơ chế | Đánh đổi trong firmware |
|---|---|
| NVS Preferences | Sẵn có trong hai core, cập nhật key nhỏ, ảnh journal cố định. Phụ thuộc partition NVS, garbage collection và khả năng ghi. |
| LittleFS | Thuận lợi cho log nối tiếp lớn hơn, cần hồ sơ partition và chiến lược fsync/rename/recovery riêng. |
| RAM/Ack-only | Chi phí ghi thấp, mất hàng đợi khi nguồn hoặc thiết bị khởi động lại. |

Chọn NVS. Mỗi bản ghi cố định có schema và checksum, ID chứa định danh nguồn, thứ tự độc lập sau reboot. NVS giữ tối đa 32 slot đã commit, staging RAM tối đa 32. Storage task đưa head ra giao tiếp MQTT sau lưu. Chỉ ACK trên topic đúng thiết bị, nội dung trùng ID head mới xóa. Nếu xóa thất bại, head được giữ cho lần retry. Slot lỗi được cách ly, không sử dụng như sự kiện hợp lệ.

API/Worker dùng uniqueness theo thiết bị và source event ID. Chỉ ACK sau ingest bền vững, kể cả bản đã lưu. Tách thời điểm xảy ra nếu firmware có giờ đồng bộ, thời điểm gửi lại và thời điểm hệ thống nhận. Sự kiện phục hồi hoặc backlog được đánh dấu historical và đi qua luồng lịch sử nên không đánh thức cảnh báo trực tiếp. Kiểm chứng bằng loopback PostgreSQL và Chromium.

Host đo bản ghi 128 B và object journal 4.168 B. Một ghi thành công cho append, một thao tác xóa khi ACK; MQTT retry không cần ghi lại. Boot ghi epoch; thay đổi pump fence có chi phí riêng. Static RAM/binary ở báo cáo build. Jitter tick, số lần ghi flash vật lý và độ bền partition cần đo thật. Kiểm tra mô phỏng mất ghi, reboot trước/sau ACK, retry, đầy và hỏng slot có trong `evidence/FIRMWARE_HOST.log`.

Khi journal đầy, firmware bảo vệ sự kiện đã commit và giữ staging trong dung lượng RAM còn lại. Khi hai tầng đều đầy hoặc mất nguồn trước commit, có thể mất event mới; telemetry phát áp lực và bộ đếm RAM trong vòng đời hiện tại. Hiện chưa có chính sách tự động loại bản ghi. Chủ dự án cần chọn giữa giữ nguyên lịch sử đã commit, quota/ưu tiên cho sự kiện nghiêm trọng hoặc thay đổi dung lượng/partition. Các lựa chọn sau cần đánh giá và phê duyệt riêng.
