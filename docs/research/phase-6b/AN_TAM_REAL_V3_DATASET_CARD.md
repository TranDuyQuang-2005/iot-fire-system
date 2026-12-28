# AN_TAM_REAL_V3

V3 là bản dữ liệu cục bộ gồm snapshot V2 bất biến và overlay nhãn incident riêng. File FRAMES_INHERITED_V2.csv.gz khớp SHA‑256 với bản Phase 6A. File INCIDENT_ANNOTATIONS.csv và annotation_overlay.json giữ nhãn đa lựa chọn, confidence, provenance, trạng thái review, liên kết cùng lượt do người dùng nhập, nhóm overlap và mốc onset chưa xác định. Không sao chép nhãn incident sang từng frame.

Phạm vi V2 gồm 5.675 dòng từ một thiết bị và 124 cụm gốc. V3 chỉ thêm annotation cho 34 cụm có telemetry quanh marker, kể cả khi mẫu chỉ có trước hoặc sau. Có một lượt gas đã xác nhận và chưa có ground truth cháy độc lập tại bản bàn giao ban đầu. Bảng progress là nguồn đếm mỗi lần import. UNKNOWN được giữ riêng với NORMAL và với không có xác nhận.

Raw REST giữ trong thư mục Phase 6A hạn chế quyền. Bundle 6B chứa dữ liệu V2 đã đổi mã, timestamp để đối chiếu và các tài liệu annotation dùng nội bộ. Không đẩy telemetry, UTC chi tiết, ghi chú, tham chiếu hoặc HTML nhúng dữ liệu lên GitHub. [Manifest](DATASET_MANIFEST.json)
