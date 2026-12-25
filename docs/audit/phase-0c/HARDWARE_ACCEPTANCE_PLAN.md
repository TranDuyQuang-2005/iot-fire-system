# Kế hoạch nghiệm thu vật lý ESP32 và Android

Dùng ESP32 và cảm biến hiện có trên bàn thử đã được chủ dự án chấp thuận. Broker/DB/device ID dành riêng cho thử nghiệm. Đo output trước bằng tải thử an toàn. Ghi version, build hash, stage, timestamp, fixture và kết quả PASS/FAIL cho từng lần. Không dùng hệ thống vận hành làm đối tượng thử.

| Ca | Đo hoặc quan sát | Tiêu chí chức năng |
|---|---|---|
| HW-01 Flame | Đo cạnh input thử đến raw, confirm và FIRE; thu nhiều lần khi nhàn và tải MQTT | So với debounce/nhịp local đã pin và ghi jitter thực tế. |
| HW-02 Pump | Ghi GPIO và tiếp điểm đồng bộ từ ON qua 30 s khi FIRE/SUPPRESSING còn hoạt động | Output cắt theo chính sách, không rearm cùng sự cố, cảnh báo tiếp tục. |
| HW-03 Relay và boot | Đo trạng thái chân/relay lúc reset, mất nguồn, ghi fence và khi Wi-Fi bận | Không có cạnh ON ngoài dự kiến; recovery hold giữ OFF. |
| HW-04 Mạng | Ngắt/reconnect, tạo tải thử, lấy phân bố tick và số lần gửi | Local vẫn hoạt động, replay lịch sử không tạo cảnh báo live mới. |
| HW-05 Power cut | Dùng bàn thử lặp mất nguồn trước ghi, trong ghi, trước ACK, sau ACK | Phục hồi ID đã commit, không sinh alert trùng, ghi nhận event chưa commit và lỗi slot. |
| HW-06 NVS | Đo free entries, số lần append/erase, queue pressure, latency p50/p95/max | Ghi số liệu và kết quả khi cả hai tầng đầy cho quyết định chính sách. |
| HW-07 Android | FCM foreground/background trên máy thử, cold/resume và Native WebView | Nội dung và mở ứng dụng đúng sự cố; cutoff và RESET hiển thị đúng, không suy diễn cấp nước. |

Ghi kết quả riêng cho từng core và build; cung cấp sơ đồ thời gian, môi trường Wi-Fi/MQTT, GPIO/relay và số đo. Phê duyệt bàn thử và phạm vi tải trước khi thao tác vật lý.
