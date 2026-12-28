# Provenance nhãn V4

- Nhãn quan sát giữ event, alert, command và telemetry có dẫn chiếu trong snapshot. ACK hoặc APPLIED xác nhận kết quả protocol. Cờ ngõ ra ghi lại trạng thái firmware.
- Nhãn hiện tượng là suy luận tách biệt. Cấp bằng chứng chỉ phản ánh chất lượng đối chiếu trong dữ liệu. Dữ liệu có báo cáo FIRE vẫn chưa đủ làm nhãn cháy độc lập. NORMAL được giữ làm nhãn firmware; ground truth âm cần đối chứng riêng.
- Nhãn xác nhận độc lập của bảng là tầng xác nhận ngoài firmware, tách provenance cụ thể. I123 mang USER_CONFIRMED và không có onset. Cụm buzzer dùng chung mẫu I123 được liên kết phục vụ đếm trùng, không kế thừa nhãn TEST của I123.
- Các frame được sao chép nguyên byte từ V3. Không lan truyền nhãn incident thành frame. Không bổ sung nội suy MQ-2. Dữ liệu quan sát và mô phỏng fault giữ nguồn riêng. Giữ các kết quả âm và lỗi coverage.
