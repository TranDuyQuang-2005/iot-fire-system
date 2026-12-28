# Định vị trí chạy trong tương lai

| Vị trí | Đầu vào và chi phí xử lý | Trạng thái |
|---|---|---|
| Backend | Telemetry có T/RH/AO/Flame. DO vắng. Có thể bảo trì lịch sử theo thiết bị và chuẩn hóa schema, kiểm riêng sampledAt/receipt và watermark nếu có. | Thiếu kiểm định topology, false alarm, nguồn nhãn và triển khai shadow được nghiệm thu. |
| Máy chủ nghiên cứu | Có sẵn snapshot, đọc input offline, chạy pandas, NumPy và artifact scikit-learn. | Đã chạy thử nghiệm host, phù hợp tái lập. |
| ESP32 edge | C++ tối giản có thể lưu window nhỏ, ESP32 có kênh đầu vào local như pin map. Tài nguyên flash, heap, CPU/WDT khi chạy đồng thời BLE/MQTT/load control cần số đo cuộc thử riêng. | Chưa profiling ESP32, không chọn triển khai edge trong phase này. |

Lịch suy luận lab là mỗi 10 giây. Native ở nhịp receipt, giới hạn tối đa 96 bản ghi và 90 giây. Ví dụ layout edge 96 phần tử × 32 byte cần 3.072 byte cho buffer, chưa gồm khung giao tiếp, đầu vào, mô hình hoặc stack. Đây là ước tính layout giả định. Artifact Python và RSS host không đại diện cho footprint firmware.
