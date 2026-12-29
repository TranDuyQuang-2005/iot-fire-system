# Checklist hoàn thành

- [x] Xác minh checkpoint, archive cũ, registry và dữ liệu nghiên cứu kế thừa.
- [x] Xác minh APK production đang cài, ADB, WebView và quyền.
- [x] Kiểm luồng HTTPS/EMQX/Supabase/REST/WebSocket và badge Android/Web qua dữ liệu thật.
- [x] Quan sát BLE discovery và xác định chặn safety trước phiên đổi Wi-Fi.
- [x] Quan sát hai đường foreground/background FCM và probe phục hồi Wi-Fi.
- [x] Bàn giao bảng benchmark hợp nhất, hai bản thảo, script demo và câu hỏi phản biện.
- [x] Khôi phục MQTT, telemetry và badge Android qua Wi-Fi B; WebSocket Web xác thực mới còn mở. [Kiểm tra ngày 29/12/2026](PRODUCTION_RECHECK_2026-12-29.md)
- [ ] Xác minh scan sau OLED khi NORMAL và có binary ID hoặc driver log.
- [ ] Nghiệm thu nốt FCM swipe, âm/rung, route payload và chống trùng app, theo phạm vi trong báo cáo.
- [ ] Multi‑WiFi stress và SoftAP trong maintenance có plan phục hồi.
- [ ] Bench an toàn cho hardware và storage policies; xác minh tenant production nếu triển khai đa tenant.
- [ ] Cohort độc lập và on-device profiling nếu đề tài chuyển sang mục tiêu AI deployment.
