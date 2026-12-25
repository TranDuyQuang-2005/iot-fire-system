# Mô phỏng 1, 5, 20 và 100 thiết bị

Firmware host sinh telemetry/event song song tối đa tám process; SQLite ghi và dispatch xen kẽ. Bảng đo write phase ban đầu trên Windows. CPU là thời gian CPU Python, RAM là cấp phát Python trong lượt ghi, DB bytes đo sau restart checks.

| Thiết bị | Telemetry | Event duy nhất | Telemetry/s | DB P50 ms | DB P95 ms | Dispatch P95 ms | CPU s | Python peak B | DB B |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 6 | 4 | 71.30 | 8.051 | 8.718 | 9.036 | 0.0625 | 7645 | 69632 |
| 5 | 30 | 20 | 70.48 | 7.988 | 9.029 | 9.509 | 0.2188 | 20296 | 69632 |
| 20 | 120 | 80 | 53.96 | 8.562 | 15.614 | 16.029 | 0.9844 | 50802 | 69632 |
| 100 | 600 | 400 | 61.23 | 8.554 | 14.389 | 14.779 | 4.0781 | 196188 | 147456 |

Không mất bản ghi ngoài dự kiến và pipeline đầu vào tự nhiên không có duplicate event. Sau DB reopen, chèn riêng mỗi thiết bị một telemetry cũ và một duplicate event, cả hai bị chặn. Đổi epoch rồi seq=1 được nhận. Mỗi thiết bị có lệnh đúng route, từ chối ACK sai device, ACK sau TIMEOUT và actor không có quyền. Actor ngoài tenant không nhận dispatch. Số ca có trong `evidence/MULTI_DEVICE_METRICS.json`.

P95 dispatch dừng ở tra quyền trong process, chưa tính delay MQTT, WAN hoặc SignalR. CPU không bao gồm child C++; RAM không bao gồm native child và SQLite RSS. Một lần mỗi quy mô làm baseline nguyên mẫu; đo lặp qua broker/DB staging trước khi đặt SLO.
