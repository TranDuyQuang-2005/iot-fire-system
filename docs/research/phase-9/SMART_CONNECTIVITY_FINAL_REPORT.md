# Nghiệm thu Smart Connectivity

Trong lần kiểm ngày 29/12, Android thấy SoftAP của ESP32 trong lúc production mất kết nối. Bằng chứng hiện tại dừng ở nhận diện SSID và quan sát OLED. [Kiểm tra ngày 29/12/2026](PRODUCTION_RECHECK_2026-12-29.md)

SC-01–25 được hợp nhất từ hồ sơ thiết bị thật. Kế thừa A → B, B → A, MQTT reconnect, không nút, OLED và bảo toàn các hồ sơ. Phase 9 qua ADB mở trang Cài đặt kết nối và quét nhận đúng quảng bá AnTam-ESP32_001. BLE discovery có thể chạy khi ứng dụng đã kết nối, còn phiên đổi Wi-Fi bị firmware ràng buộc khi state phù hợp.

Ở đợt nghiệm thu ban đầu, ESP32 báo HOT/MANUAL và cổng provisioning yêu cầu NORMAL và các điều kiện an toàn khác. Dừng trước nút mở phiên. Không ép thiết bị về NORMAL hoặc AUTO. Wi-Fi Scan backend cũ vẫn ghi **FAIL 0/4**. Chưa phân biệt SDK từ chối bắt đầu hay báo lỗi khi hoàn tất; firmware đang chạy chưa xác minh byte-level. Ca Android offline discovery và GATT đến lời nhắc OLED có bằng chứng cũ. Việc tắt Internet Android riêng trong ca FCM không làm thành ca offline provisioning đạt.

Multi‑WiFi sai mật khẩu, đủ năm hồ sơ, sửa/xóa thứ tự, write timeout và recovery cần cửa sổ bảo trì, chỉ dùng hồ sơ thử. SoftAP cần tình huống toàn bộ AP không khả dụng và phương án cứu được xác nhận. Không xóa NVS, thao tác router hoặc ngắt liên lạc ESP32. [Ma trận](MASTER_ACCEPTANCE_MATRIX.csv) · [Bản sửa đã thử](../../audit/smart-connectivity-real-device/FINAL_FIX_FCM_ACCEPTANCE.md)
