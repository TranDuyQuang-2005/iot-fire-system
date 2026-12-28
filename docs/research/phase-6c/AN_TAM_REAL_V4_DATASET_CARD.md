# AN_TAM_REAL_V4

Một snapshot từ một thiết bị, 5.675 frame lịch sử được kế thừa nguyên byte từ V3. V4 bổ sung overlay incident, provenance và các phase trước/trong/sau. Đặc trưng gồm đường trạng thái, mode, giới hạn và biến thiên nhiệt/ẩm DHT hợp lệ, giá trị MQ-2, cờ Flame, ngõ ra, RSSI, uptime, timestamp và cờ lỗi/chất lượng. Số mẫu cửa sổ có thể bằng 0 trong marker. Không có thời lượng exposure hoặc onset độc lập được suy ra từ thời gian backend.

V4 có 34 cụm, 21 nhóm mô tả, sáu block chồng mẫu và một lượt thử chủ dự án đã xác nhận. Bảng training/test đánh dấu 0 ca đủ điều kiện supervised fire. Nhãn weak phù hợp cho agreement, khảo sát tín hiệu và phân nhóm. Nhãn hoạt động hệ thống có thể dùng cho mô tả. Cờ replay_candidate chỉ chọn những đoạn có mẫu cảm biến và hiện tượng phù hợp, cần đối chiếu biên, prehistory và host trước khi chạy.

Các tệp riêng tư gồm FRAMES_INHERITED_V3.csv.gz, INCIDENT_ANNOTATIONS.csv, INCIDENT_OVERLAY.json. Manifest và sidecar kiểm toàn vẹn. Dataset production thô Phase 6A tiếp tục lưu ở thư mục hạn chế riêng.
