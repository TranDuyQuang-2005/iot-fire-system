# Tái lập và truy xuất bằng chứng

1. Đối chiếu CHECKPOINT.txt và MANIFEST.sha256 của gói. Dữ liệu lớn, APK đã ký, raw telemetry và secret giữ cục bộ theo ACL. Kiểm checksum dựa trên manifest Phase 6C–8 và hồ sơ release.
2. Dùng MASTER_EVIDENCE_REGISTRY.csv để tra test, môi trường, commit đính kèm bằng chứng và link dòng. MASTER_ACCEPTANCE_MATRIX.csv là ảnh chụp trạng thái nghiệm thu hiện tại. Trạng thái của trace production và nghiên cứu giữ riêng.
3. Các kết quả thống kê trong AI_BENCHMARK_MASTER.csv, TWIN_COVERAGE_FINAL.csv và RELIABILITY_BENCHMARK_MASTER.csv ghi nguồn dòng, không huấn luyện lại. Mỗi protocol bảo toàn seed, cohort, deadline và quy ước abstention. Với packet loss, xem score theo ngày và đường transport riêng.
4. Đọc [Phase 5](../phase-5/EXPERIMENT_REPRODUCIBILITY.md), [Phase 7](../phase-7/PHASE7_PROTOCOL_LOCK.json), [Phase 8](../phase-8/REPRODUCIBILITY_GUIDE.md). Model tham chiếu Phase 8 phục vụ offline và yêu cầu byte code cùng dependency; không nạp pickle ngoài gói tin cậy.
5. Mã Phase 9 có trình tạo registry, probe service đọc, quan sát UI thật và test FCM một thiết bị. Hai script FCM và thao tác ADB thực chỉ chạy trong phạm vi người dùng cho phép. Tạo bằng chứng mới không đồng nghĩa tạo holdout nghiên cứu mới.
