# Bổ sung cho báo cáo khoa học tiếng Việt

Bản bổ sung Phase 11 dùng cho các mục Triển khai, Kết quả thực nghiệm và Giới hạn của báo cáo Phase 10. Số lượng thí nghiệm và bảng phương pháp ở báo cáo gốc được giữ.

**Triển khai và kết quả sản phẩm.** Android 1.3.2 / 8 đã xác minh trên điện thoại với năm chuỗi production. MQ-2 trình bày ADC thô. ESP32 af01c21 đạt quét Wi-Fi 3/3 khi điện thoại online và 3/3 khi offline. BLE offline và SoftAP có phiên đã lưu A với đối chiếu MQTT/telemetry. Chủ dự án xác nhận tự chuyển mạng và MQTT phục hồi, chưa có số đo recovery latency cho ca này.

**Kết quả nghiên cứu.** Các bằng chứng riêng gồm 73/73 frame đối chiếu host, cutoff 30.000 ms trên đồng hồ ảo, 27/33 → 33/33 commit unique ở một fixture mất MQTT và F1 0,889 trên bảy lượt Mendeley đã mở. Lượt mất dữ liệu kéo dài trong cohort đó có bảy kết quả UNKNOWN. Hybrid tư vấn ngoại tuyến, Logic V3 điều khiển tại biên.

**Giới hạn bổ sung.** Việc tự mở SoftAP khi không còn mạng đã lưu, các phép đo tải/NVS và kiểm định AI độc lập vẫn chờ điều kiện. Quan sát production đọc dữ liệu đã persist và event backend theo cửa sổ UTC. P95 khoảng ghi không đại diện tỷ lệ mất gói hoặc độ trễ kết nối Wi-Fi/MQTT. [Bằng chứng định lượng](PRODUCTION_STABILITY_REPORT.md) · [Ma trận](SCIENTIFIC_EVIDENCE_MATRIX.csv)
