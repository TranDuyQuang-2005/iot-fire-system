# Hồi quy Rule Baseline V3

Ứng viên Phase 10 chứa thay đổi ở phần lập lịch scan/station và cổng setup. Đối chiếu Git với checkpoint kiểm tra các file Rule Catalog, chuyển trạng thái, C++ điều khiển, ACK/Watermark, watchdog và GPIO. Kế thừa 141 rule, 33 chuyển trạng thái, 7 trạng thái, hysteresis 32/30 °C, cutoff 30 giây và RESET F11. Các thử nghiệm logic đã có giữ theo phạm vi host; phần cứng reset và cutoff thuộc HW-02/HW-03.

Kiểm thử mới tập trung vào xung đột giữa scan và association, phản hồi portal khi có HTTP trì hoãn và kiểm build. Xem [nghiệm thu kỹ thuật](WIFI_SCAN_ROOT_CAUSE_REPORT.md) và [catalog](../../audit/RULE_CATALOG.csv).


Đối chiếu candidate với checkpoint cho thấy các tệp thay đổi thuộc header provisioning, portal, Wi-Fi profile và test. Host MSVC chạy hai test và ghi PASS. PlatformIO esp32dev build fixture PASS. Phép thử portal mock PASS. Không có phép đo vật lý mới cho cutoff hoặc ROM boot.
