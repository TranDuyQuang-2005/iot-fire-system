# Phân tích tự động Phase 6C

Phase 6C dùng cùng hai gói có checksum của 6A và 6B. 5.675 frame và 34 cửa sổ được đối chiếu với 218 event, 94 alert và 118 command. Tách thời gian thiết bị báo xảy ra, thiết bị gửi, database nhận, lệnh yêu cầu và thời gian lệnh được ghi thực hiện. Telemetry không có timestamp gửi được lưu nên dùng ReceivedAt và uptime riêng. Bảng riêng tư ghi cả UTC và UTC+7, phân biệt evidence trong marker với log bối cảnh ±30 giây. Cửa sổ đặc trưng trước và sau dùng đến 300 giây như Phase 6B.

33/33 cụm còn mở có bằng chứng quan sát hệ thống, trong đó 32 có event, alert hoặc xác nhận lệnh. 30 có thể đề xuất hiện tượng theo rubric. Ba cụm chưa xác định được hiện tượng vật lý, trong đó hai có smoke warning và một có log chuyển chế độ. 19 nhãn MULTIPLE_ACTIVITIES có danh sách hiện tượng chi tiết, ví dụ backend báo mất kết nối và uptime phù hợp với một lần khởi động, hoặc Flame được ghi cùng trạng thái FIRE. Không dùng nhãn gộp như một lớp cháy.

Phân biệt backend mất liên lạc với mất Wi-Fi, MQTT, nguồn hoặc lỗi ingestion. Lệnh đã ACK/APPLIED xác nhận giao thức ghi nhận, còn cờ FanOn/PumpOn/BuzzerOn là báo cáo firmware. Smoke warning thiếu ADC đồng thời chỉ có giá trị log. ADC thấp có thể nhận diện phản ứng tín hiệu. FlameDetected, FlameConfirmed và trạng thái FIRE mô tả tín hiệu và logic V3. Mỗi tham chiếu bảng có mã dòng nội bộ của snapshot và chỉ được nối trong phạm vi sao lưu cục bộ. Các lần uptime giảm mạnh và bắt đầu thấp được ghi như dấu hiệu startup. Git xác nhận revision mã dùng để giải thích semantics, dữ liệu không lưu hash firmware cho từng frame nên chưa gắn FIRMWARE_UPDATE.

34 cụm thành 21 nhóm mô tả qua 13 liên kết cùng bản ghi mất kết nối, cùng RESET, cùng chuỗi output/rule, cùng ADC thấp hoặc lệnh MANUAL tiếp nối. Sáu block chồng cửa sổ vẫn dùng cho leakage. Những nhóm mô tả không được xem là 21 thử nghiệm độc lập. Có đúng một lượt thử khí chủ dự án xác nhận từ V3.

Chi tiết từng cụm, timeline, quality và bằng chứng nằm trong INCIDENT_33_CLASSIFICATION.csv và INCIDENT_EVIDENCE_MATRIX.csv của gói riêng tư. [Rubric](INCIDENT_CONFIDENCE_REPORT.md)
