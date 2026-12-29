# Kiểm chứng Digital Twin

| Chỉ tiêu | Bằng chứng kế thừa | Phạm vi |
|---|---|---|
| State và actuator | 73/73 frame khớp ở 5 ca Phase 3 không phân đoạn, trong 6 fixture có 92 frame | Replay C++ trên host |
| Timing | Bơm bật đúng 30.000 ms theo clock ảo Phase 5 | Kiểm cutoff logic, chưa đo tiếp điểm |
| Guard và transition | 14 cạnh và 11 hold/boot Phase 3, thêm 8 dòng chuyển trong Phase 4. Ma trận 33 điều kiện hợp nhất theo dòng | Coverage có phân tầng, không suy ra đủ 141 rule |
| Cách ly advisory | 243/243 đối chiếu Phase 4 và 150 tổ hợp Phase 8, giữ riêng từng protocol | Mã điều khiển host |
| Đối chiếu dữ liệu thật | 15/15 frame MQTT ở trạng thái gần ổn định; một tập khác ghép được 42/44 cửa sổ | Chưa đo timing vật lý |
| Multi-device | 1, 5, 20, 100 thiết bị ảo với nguồn input và clock mô phỏng | Không ngoại suy tải production |

Harness thay ADC, GPIO, NVS và clock bằng adapter, đồng thời dùng lại logic firmware. Replay JSON giữ trace giữa trạng thái, output và clock ảo. Không có phép đo vật lý mới ở checkpoint này. [Phase 10](../phase-10/DIGITAL_TWIN_FINAL_EVALUATION.md) · [Coverage](../phase-9/TWIN_COVERAGE_FINAL.csv) · [Kết quả đa thiết bị](../../audit/phase-1a/MULTI_DEVICE_SIMULATION_REPORT.md)
