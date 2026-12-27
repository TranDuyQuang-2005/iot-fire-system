# Thiết kế MQTT topic và quyền

| Phạm vi | Dạng topic | Quyền |
|---|---|---|
| Hiện hữu | `iot/fire/device/{device}/telemetry`, `event`, `command-response` | Firmware publish, backend ingest subscribe. |
| Hiện hữu | `iot/fire/device/{device}/command`, `event-ack` | Service được quyền publish, firmware đích subscribe. |
| Twin | `sim/device/{SIM-id}/{channel}` | File/in-process; dùng broker staging riêng nếu tích hợp thêm. |

Provision theo principal của thiết bị. Kiểm device ID trên topic và payload, lookup tenant từ membership. Event ACK ràng buộc ID. Command response chỉ tiến trạng thái ứng với device. Giữ ID/topic khi đổi phòng; chuyển tenant cần audit và cấp lại quyền. Không cấp wildcard cho device principal.

Tách broker, credentials, DB và consumers theo môi trường. Production ingress cần deny namespace SIM và đối chiếu provisioning. Prototype không gửi command thật/FCM. ACL Phase 0C dùng Aedes fixture; broker triển khai và TLS còn thuộc staging.
