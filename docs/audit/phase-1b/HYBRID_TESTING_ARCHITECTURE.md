# Kiến trúc Hybrid Testing

| Cấu hình | Vật lý theo thiết kế | Twin theo thiết kế | Lần chạy hiện tại |
|---|---:|---:|---|
| Baseline | 1 | 0 | 0 + 1 SIMULATED |
| Nhỏ | 1 | 4 | 0 + 5 SIMULATED |
| Trung bình | 1 | 19 | 0 + 20 SIMULATED |
| Lớn | 1 | 99 | 0 + 100 SIMULATED |

Loopback dùng broker và PostgreSQL riêng với principal ngẫu nhiên theo thiết bị, HTTP/SignalR xác thực và mã thiết bị SIM-E2E. Trace Twin chuyển sang topics staging có device binding. Một command từ route stage được đưa vào firmware host offline, rồi trả response tới chính topic SIM. Profile dùng chỉ cho SIM; API staging không điều khiển REAL_DEVICE.

Hybrid thật yêu cầu profile bench riêng và phê duyệt báo cáo setup: principal vật lý duy nhất, room và nguồn REAL_DEVICE trong registry, kết nối broker bench đã duyệt, chỉ mở quyền thao tác vật lý theo phạm vi nghiệm thu. Không dùng topic/credential production. Rollback tắt profile và giữ raw trace ở vùng riêng. Bốn lượt hybrid thật BLOCKED.
