# Kiểm tra phục hồi sau nghiệm thu

**Cập nhật 29/12/2026.** Kiểm lại ADB và COM7 đạt. Android hiển thị mất kết nối ESP32, EMQX không có phiên và Supabase chưa có telemetry mới. Một lần quét Wi-Fi mới thấy SoftAP. [Kiểm tra ngày 29/12/2026](PRODUCTION_RECHECK_2026-12-29.md) Kiểm tra tiếp theo xác nhận ESP32 vẫn offline. Kết quả dưới đây thuộc cửa sổ nghiệm thu trước đó.

Trước thử, Android có Wi-Fi bật, dữ liệu di động tắt, Bluetooth bật. Ca FCM offline chỉ tắt Wi-Fi trên điện thoại, sau đó bật lại. Probe Force Stop kết thúc bằng mở lại đúng MainActivity. Không xoá dữ liệu, không đổi app version hay cấu hình hệ thống dài hạn. Ca lock bật lại màn hình, PIN do chủ thiết bị nhập trên điện thoại.

ESP32 giữ nguyên kết nối, mode và output trong quan sát. Không mở COM7, đổi hồ sơ, chạy captive portal, ngắt router hoặc tác động tải. Không có ca rollback production cần triển khai. Web/Worker/Supabase/EMQX giữ cấu hình. Kiểm lại HTTPS, session MQTT và telemetry mới sau các phép thử, giữ log tổng hợp trong gói bàn giao. [Nghiệm thu end-to-end](PRODUCTION_END_TO_END_REPORT.md)
