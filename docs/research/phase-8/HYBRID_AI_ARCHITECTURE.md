# Kiến trúc Hybrid nghiên cứu

Rule Engine V3 giữ xử lý safety hiện hữu. Nhánh advisory đọc bản sao dữ liệu, thực thi chuỗi quality → feature causal → risk estimate → kiểm tra độ mới → ALERT/NO_ALERT/UNKNOWN cho mô hình ngoại miền. Nhánh Native dùng SENSOR_RESPONSE, OBSERVATION_AVAILABLE và UNKNOWN để mô tả dữ liệu cảm biến, tránh gắn nhãn cháy hoặc an toàn.

- **FULL_SENSOR** đối chứng nghiên cứu Mendeley, không đưa sang schema An Tâm.
- **COMMON_SENSOR** dùng °C và %RH, kiểm cặp kênh còn hợp lệ. Một kênh chỉ có score khi độ tin cậy dữ liệu và biên score đáp ứng policy đã khóa.
- **AN_TAM_NATIVE** tách detector MQ‑2 khỏi cờ Flame và trend nhiệt/ẩm, chấp nhận trạng thái UNKNOWN. Tất cả output, state, mode và lệnh của firmware nằm ngoài feature.

Khối hybrid gồm model đầy đủ và rule proxy excursions khi có ít nhất ba modality, thermal fallback khi điều kiện không đủ. Đây là kiến trúc offline; score, feature và tag provenance có thể được ghi trong báo cáo, tập dữ liệu hoặc sidecar. Không có API, MQTT hoặc device client để biến advisory thành hành động.
