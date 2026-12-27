# Kiến trúc nghiên cứu tích hợp

```mermaid
flowchart LR
    V3["ESP32 và Rule Engine V3"] --> Pipe["Pipeline outbox, ACK, watermark"]
    Pipe --> Archive["Telemetry và sự kiện"]
    Archive --> Twin["Replay C++ Digital Twin"]
    Archive --> Quality["Kiểm tra chất lượng"]
    Fault["Fault injection cô lập"] --> Twin
    Fault --> Quality
    Quality --> AI["Risk score hoặc bất thường"]
    Twin --> View["Báo cáo ngoại tuyến"]
    AI --> View
```

Kênh sản phẩm cung cấp telemetry chỉ đọc và bằng chứng đã lưu. Twin chạy firmware logic trên host, mô phỏng kịch bản và đối chiếu trace. AI nhận đặc trưng causal có dấu chất lượng. Kết hợp tín hiệu AI với quan sát V3 chỉ ở báo cáo và không có đường ghi ngược. Gói mang theo trace dạng JSON và biểu đồ có thể dựng lại. Kết nối advisory Dashboard hoặc Worker là giai đoạn tương lai cần nghiệm thu riêng.
