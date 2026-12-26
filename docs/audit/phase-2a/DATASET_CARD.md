# Dataset card · Research observations v1

Phiên bản `research-observations-v1`. Thành phần gồm UCI 357, UCI 224 và bốn trace Twin từ Phase 1A. Định danh và giấy phép nguồn trong `DATASET_LICENSES.md`, schema `DATA_SCHEMA.json`, dấu vết thống kê và nguồn gốc trong `evidence/`. Hồ sơ nghiệm thu phần cứng bổ sung 27 quan sát An Tâm thật từ một bo trong điều kiện môi trường bình thường.

UCI 357 là một phòng với ba phiên, lấy mẫu xấp xỉ một phút, nhiệt Celsius, ẩm tương đối, lux, CO₂ ppm; nhãn occupancy đo bằng camera. UCI 224 là 10 batch trải trên 36 tháng, 16 MOS, 128 đặc trưng tổng hợp. Twin tách event và telemetry, có scenario, boot metadata khi sẵn có, timestamp logic và nhãn quyết định firmware. Nhãn public và Twin phục vụ câu hỏi riêng, không dùng làm fire ground truth.

Bias chính gồm ít phòng và ít cấu hình bo, khác modality, mất metadata, indoor occupancy có tác nhân thông thường, gas công nghiệp không đại diện khói cháy, và Twin lặp lại hành vi firmware. Thiếu dữ liệu test cháy độc lập. Không có danh sách loại bỏ ở lần chạy này. Không chọn train/test theo dòng.

Phiên bổ sung chỉ lập hồ sơ chất lượng SB112 44.567 dòng từ năm workbook nguồn CC BY 4.0, chưa nhập vào canonical train/eval. Ghi SHA-256, đơn vị, timestamp và thứ tự theo sheet. Các kích thích bench của nguồn được ghi ngoài firmware An Tâm, nhưng chưa có onset per-row hoặc cặp nhiễu đủ để làm holdout dự báo. Khi đủ metadata, giữ tất cả cảm biến của một lượt trong cùng split. [Zenodo SB112](https://zenodo.org/records/6616632)

Hai cửa sổ `AN_TAM_REAL` đã được phê duyệt độc lập, mỗi cửa sổ tối đa 30 giây. Có 12 mẫu UART của firmware staging đầu và 15 mẫu MQTT của firmware sửa watchdog. Trace đã bút danh. Cả hai giữ V3 và ghi hash firmware. MQTT có sample time, receive time, boot ID, epoch và sequence. UART chỉ có thời gian nhận. Nhãn `null`, nguồn diễn giải state `FIRMWARE_RULE`. Cờ actuator là giá trị firmware báo. Các trace phục vụ kiểm schema và observability.

Tái lập tại root bằng `python -B tools/phase-2a/data.py --out <work> --public --twin docs/audit/phase-1a/evidence/incident.json docs/audit/phase-1a/evidence/risk.json docs/audit/phase-1a/evidence/stale.json docs/audit/phase-1a/evidence/phase0b-replay.json` sau khi cài `tools/phase-2a/requirements.txt`. So raw và canonical SHA trong manifest. Các file public lớn lấy lại từ nơi phát hành.
