# Khả năng tương thích phần cứng

Bộ ESP32 hiện tại dùng DHT22 GPIO18, MQ‑2 AO GPIO34, MQ‑2 DO GPIO35, Flame GPIO23, OLED GPIO32/33, relay bơm GPIO21, relay quạt GPIO25 và còi GPIO19. Nền tảng serial nhận ra CP210x COM7. Thiết bị báo mode và trạng thái, dữ liệu gửi nhiệt/ẩm/AO/Flame. DO chỉ được firmware đọc và viết Serial. Không cấp một nguồn quan sát DO mới trong Phase 9.

COMMON_SENSOR dùng °C/%RH với điều kiện kiểm clock, calibration và vị trí. AN_TAM_NATIVE dùng AO và Flame native để phát hiện phản ứng tín hiệu. FULL_SENSOR của Mendeley còn đòi CO, CO₂, H₂, PM, UV và VOC; các kênh này không tương đương với MQ‑2 và Flame. Bộ hiện tại đã đủ cho thu dữ liệu và chẩn đoán ngoại tuyến. Việc thêm PM hoặc phần cứng phải dựa trên mục tiêu và kết quả validation, không phải điều kiện để đóng phase hiện tại. [Ma trận kênh](../phase-8/SENSOR_COMPATIBILITY_MATRIX.csv)
