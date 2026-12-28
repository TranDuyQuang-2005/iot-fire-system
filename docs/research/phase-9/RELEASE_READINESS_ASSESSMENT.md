# Mức sẵn sàng sản phẩm

Production đang phục vụ luồng telemetry có xác thực và realtime. APK production 1.3.0/6 đã xác minh chữ ký và hash trên thiết bị. FCM TEST có bằng chứng Android nhận ở foreground/background và phục hồi Wi-Fi ở ca riêng. Không có lỗi mã mới đủ nguyên nhân để build/deploy. Giữ mốc rollback Worker/Hosting đã có và không phát hành APK mới. Đề tài nghiên cứu dùng artifacts khóa từ Phase 0–8.

Đầy đủ nghiệm thu phần cứng và tính năng provisioning chưa đạt. Chờ state NORMAL tự nhiên cho GATT/OLED và Wi-Fi scan, sau đó cân nhắc SoftAP và mở thêm maintenance scope nếu có phương án phục hồi. Cần trace watchdog, version runtime và safe-bench prerequisites trước HW-01–06. Single-site production xác thực có bằng chứng; kiểm chéo tenant đã nằm trong staging và còn thiếu ở production. Không coi sản phẩm phù hợp multi-tenant production cho đến khi có scope đầy đủ. [Bảng việc còn lại](REMAINING_CRITICAL_TASKS.md)
