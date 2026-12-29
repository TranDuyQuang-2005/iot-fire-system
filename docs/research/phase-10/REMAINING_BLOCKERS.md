# Các điều kiện còn chặn nghiệm thu

1. **Mạng A.** Hai lượt có dấu thất bại ở BLE hết hạn và kết nối STA chưa thành công. B đang phục vụ. Xác minh mạng 2,4 GHz và thu mã STA/DHCP để phân biệt lỗi. Giữ hotspot B khi nó là đường truyền duy nhất đã quan sát.
2. **Runtime, scan và provisioning.** Hash ELF/binary cục bộ không định danh image đang chạy. Cần dấu runtime hoặc log nạp/verify có nguồn gốc, và phạm vi reset/nạp được xác nhận an toàn. Sau đó chạy scan 3/3 online và 3/3 offline, BLE từ đầu khi Android offline và SoftAP qua STA/DHCP/TLS/MQTT.
3. **Web xác thực.** Phiên mới yêu cầu tài khoản được phép để ghi mã 101, frame sequence, watermark và client đồng nhất. Endpoint public và chứng từ Phase 9 đã đủ cho kiểm tra kết nối ở các phạm vi riêng.
4. **Phần cứng.** Nghiệm thu HW-01–03, HW-05–06 cần thiết bị đo và biện pháp bảo vệ tải. HW-04 còn cần dữ liệu recovery latency/jitter dài hơn.
5. **AI.** Cần cohort mới có nhãn dương, âm và mốc thời gian độc lập trước Shadow Mode. Tiếp tục công việc tại phạm vi ngoại tuyến.

## Phát hành An Tâm 1.3.1

- BLE offline, SoftAP và mạng A thật cần cần chủ tương tác OLED và xác nhận thiết bị.
- HW-01–06 cần cần bàn thử, thiết bị đo và điều kiện an toàn.
- GitHub cần thiếu ca thật bắt buộc.
- Nghiệm thu cuối theo ca thiết bị thật mới quyết định merge main.
- Mạng A, Wi-Fi Scan thật, BLE offline và SoftAP cần bằng chứng riêng trước khi chốt.
