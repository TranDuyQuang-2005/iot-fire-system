# F11 · RESET thủ công có điều kiện

Người vận hành ADMIN mở hành động RESET hiện có và xác nhận đã kiểm tra hiện trường. Backend lưu `RequestedBy`, attestation, device, command và trạng thái cuối. Server chỉ phát khi có đích, điều kiện trạng thái và metadata hợp lệ. Firmware kiểm boot, đồng hồ, hạn và attestation, rồi kiểm lại khói/gas/lửa/DHT ở mẫu môi trường mới. DHT lỗi hoặc cũ dẫn đến từ chối. Các ngưỡng 30/32°C tiếp tục phục vụ làm mát.

RESET có kết quả riêng với ACK cảnh báo và đọc thông báo. Firmware phản hồi lý do cụ thể như `RESET_FLAME_ACTIVE`, `RESET_DHT_INVALID`, `RESET_DHT_STALE`, `RESET_SMOKE_OR_GAS` hoặc `COMMAND_EXPIRED`. Ưu tiên đánh giá cháy và xử lý tái cháy trong khi RESET đang chờ, nên một yêu cầu cũ không xóa sự cố mới.

Host kiểm attestation, lửa, khói, gas, DHT lỗi/cũ, hạn, duplicate, lấy mẫu lại và sự cố tiếp theo. Loopback I11/I12/I14 kiểm 401, 404, 409, 403, dispatch và record actor/reason. Kết quả firmware APPLIED nghĩa là đã đặt lại theo điều kiện phần mềm. Native Android và việc kiểm tra thực địa còn cần nghiệm thu.
