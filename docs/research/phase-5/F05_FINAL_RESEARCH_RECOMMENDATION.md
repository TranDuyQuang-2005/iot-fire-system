# Đề xuất nghiên cứu F05 có điều kiện

Dùng **durable FIFO làm đối chứng chính** khi ưu tiên bảo toàn telemetry và trong các ca reboot/ACK đã đo. Đưa **giữ chỗ tĩnh 25%** vào bench khi yêu cầu về mất sự kiện nghiêm trọng ưu tiên hơn tổng số sự kiện mất. Xác định ngân sách sự kiện và P95 từng lớp trước khi thử. Giữ chỗ thích nghi không được chọn làm mặc định từ bằng chứng hiện tại. Giới hạn tuổi bổ sung giúp phục vụ record thường đến hạn khi hai lớp cùng chờ, nhưng có thể tăng độ trễ record nghiêm trọng.

Mô phỏng giữ record đã vào outbox qua reboot và chỉ dọn sau ACK. Khi queue đầy vẫn phải tính mất ở admission theo lớp. Ở burst nghiêm trọng với 32 slot, bản giữ chỗ tĩnh vẫn mất 14 event nghiêm trọng. Giới hạn hữu hạn không thể đảm bảo zero loss với tải vào không giới hạn.

Trước khi chọn chính sách thực tế, cần biết dung lượng NVS, kích thước record, tuổi thọ flash, tính nguyên tử khi mất điện giữa ghi và ACK, tải theo lớp, ngưỡng mất và giới hạn chờ thực tế. Tất cả các con số ở đây từ mô phỏng, chưa đủ duyệt thay đổi production.
