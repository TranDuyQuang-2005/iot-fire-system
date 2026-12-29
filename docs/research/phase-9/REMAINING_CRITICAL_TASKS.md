# Việc tối thiểu còn lại

1. Giữ Wi-Fi B trong khi xác minh đường Wi-Fi lâu dài, sau đó đối chiếu MQTT, telemetry và frame WebSocket xác thực ở Web. [Kiểm tra ngày 29/12/2026](PRODUCTION_RECHECK_2026-12-29.md)
2. Xác định image qua log verify lịch sử hoặc dấu runtime. Lấy log phân biệt SDK start/result cho lỗi scan 0/3 online và 0/1 offline. Kết thúc ca xác thực BLE từ đầu trong khi Android offline. Không đổi trạng thái thiết bị để vượt gate.
3. Đóng các mục FCM chưa có dấu nhận cụ thể ở trạng thái swipe, âm/rung và deep-link payload. Một notification trực tiếp thành công đã cung cấp đối chứng. Đọc riêng hành vi Force Stop và thử trên notification TEST tại một máy.
4. Nếu cần chứng nhận đầy đủ sản phẩm, duyệt cửa sổ bảo trì Multi-WiFi/SoftAP có mạng thử và phương án phục hồi riêng. Để đo HW-01–06 cần bench có bảo vệ và phương án quan sát đầu ra ở reset/mất nguồn.
5. Giữ FIFO hiện hành cho tới khi có số đo NVS và quyết định overflow. Nếu chuyển production sang đa tenant, xác minh policy scope bằng tài khoản/fixture phù hợp và chưa mở quyền.
6. Bàn giao nghiên cứu ở phạm vi offline. Chỉ mở phase shadow AI khi có cohort độc lập và test resources an toàn.
