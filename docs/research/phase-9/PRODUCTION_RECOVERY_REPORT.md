# Kiểm tra phục hồi sau nghiệm thu

**Cập nhật 29/12/2026.** ESP32 mất kết nối ở đầu đợt kiểm, sau đó tự nối lại qua Wi-Fi B khi bật hotspot Windows 2,4 GHz. EMQX có phiên, Supabase nhận dữ liệu mới và Android hiện «Đã kết nối». B đang bật tạm theo xác nhận của chủ thiết bị. [Kiểm tra ngày 29/12/2026](PRODUCTION_RECHECK_2026-12-29.md) Điện thoại đã trở lại cấu hình Wi-Fi, dữ liệu di động và Bluetooth ban đầu. Kết quả dưới đây thuộc cửa sổ nghiệm thu ban đầu.

Trước thử, Android có Wi-Fi bật, dữ liệu di động tắt, Bluetooth bật. Ca FCM offline chỉ tắt Wi-Fi trên điện thoại, sau đó bật lại. Probe Force Stop kết thúc bằng mở lại đúng MainActivity. Không xoá dữ liệu, không đổi app version hay cấu hình hệ thống dài hạn. Ca lock bật lại màn hình, PIN do chủ thiết bị nhập trên điện thoại.

ESP32 giữ nguyên kết nối, mode và output trong quan sát. Không mở COM7, đổi hồ sơ, chạy captive portal, ngắt router hoặc tác động tải. Không có ca rollback production cần triển khai. Web/Worker/Supabase/EMQX giữ cấu hình. Kiểm lại HTTPS, session MQTT và telemetry mới sau các phép thử, giữ log tổng hợp trong gói bàn giao. [Nghiệm thu end-to-end](PRODUCTION_END_TO_END_REPORT.md)
