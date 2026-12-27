# Kế hoạch nghiên cứu An Tâm, Phase 2B–3

Checkpoint sản phẩm gốc là `f8efafbb8de40535f1cfe1555287a7fe445c22ed`. Bảy gói bàn giao trước được kiểm tra tính toàn vẹn và đối chiếu với `docs/audit`. Danh mục nghiệm thu phân biệt bằng chứng kế thừa, thí nghiệm mới và ca bị chặn. Xem [registry](RESEARCH_TASK_REGISTRY.csv) và `evidence/INHERITED_ARCHIVES.json` trong gói.

1. Phase 2B khóa holdout G5, lập hồ sơ nguồn và kiểm tra chất lượng, sau đó so sánh mô hình trên G1–G4.
2. Phase 2C mở rộng bao phủ bằng replay trên C++ firmware hiện hành.
3. Phase 2D so sánh các cơ chế giao nhận trong mô phỏng cô lập.
4. Phase 3 ghép dữ liệu, fault injection và tư vấn ngoại tuyến bằng một trace lặp lại được.

141 rule, 33 điều kiện chuyển trạng thái, bảy trạng thái, hysteresis 32°C/30°C, cutoff 30 giây, F05, F11, F16, BLE, Multi-WiFi và SoftAP thuộc baseline sản phẩm. Mô hình và harness thuộc phạm vi nghiên cứu. ESP32, Android, cấu hình cloud và dữ liệu production nằm ngoài phạm vi chỉnh sửa.
