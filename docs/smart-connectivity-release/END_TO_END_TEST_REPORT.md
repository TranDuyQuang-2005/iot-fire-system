# End-to-end

Đã đọc COM7 thụ động 14 giây với firmware cũ. Các khung quan sát báo NORMAL/AUTO, Wi-Fi offline, MQTT offline. Không ghi nhận watchdog reset trong phạm vi đọc. Worker health 200, REST danh sách thiết bị và WebSocket unauthenticated trả 401. Firebase login 200. Credential thiết bị xác thực với EMQX; ACK nhận được SUBACK 0 sau cập nhật ACL. Backend API trả 202 cho bản tin thử trên topic ACK đối chứng. Những phép đo này chưa chứng minh telemetry mới, ACK của sự kiện thật hoặc dashboard realtime có xác thực.

Chuỗi ESP32 → EMQX → Worker → Supabase → Web/Android chưa được nghiệm thu live. Không dùng dữ liệu cũ làm bằng chứng online. Digital Twin được bổ sung bằng các ca host về điều kiện mở phiên, cooldown và quyền chủ phiên. Chưa mô phỏng RF/timing thực, chưa nghiệm thu Hybrid Multi-device, FCM, Native WebView hay độ bền NVS thật. Serial mới chỉ là quan sát trạng thái của firmware staging, không có nhãn cháy độc lập hoặc kết quả Phase 2B.
