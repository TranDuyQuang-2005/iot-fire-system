# Dataset card · Research observations v1

Phiên bản `research-observations-v1`. Thành phần gồm UCI 357, UCI 224 và bốn trace Twin từ Phase 1A. Định danh và giấy phép nguồn trong `DATASET_LICENSES.md`, schema `DATA_SCHEMA.json`, dấu vết thống kê và nguồn gốc trong `evidence/`. Dữ liệu An Tâm thật chưa được thu.

UCI 357 là một phòng với ba phiên, lấy mẫu xấp xỉ một phút, nhiệt Celsius, ẩm tương đối, lux, CO₂ ppm; nhãn occupancy đo bằng camera. UCI 224 là 10 batch trải trên 36 tháng, 16 MOS, 128 đặc trưng tổng hợp. Twin tách event và telemetry, có scenario, boot metadata khi sẵn có, timestamp logic và nhãn quyết định firmware. Nhãn public và Twin phục vụ câu hỏi riêng, không dùng làm fire ground truth.

Bias chính gồm ít phòng và ít cấu hình bo, khác modality, mất metadata, indoor occupancy có tác nhân thông thường, gas công nghiệp không đại diện khói cháy, và Twin lặp lại hành vi firmware. Thiếu dữ liệu test cháy độc lập. Không có danh sách loại bỏ ở lần chạy này. Không chọn train/test theo dòng.

Tái lập tại root bằng `python -B tools/phase-2a/data.py --out <work> --public --twin docs/audit/phase-1a/evidence/incident.json docs/audit/phase-1a/evidence/risk.json docs/audit/phase-1a/evidence/stale.json docs/audit/phase-1a/evidence/phase0b-replay.json` sau khi cài `tools/phase-2a/requirements.txt`. So raw và canonical SHA trong manifest. Các file public lớn lấy lại từ nơi phát hành.
