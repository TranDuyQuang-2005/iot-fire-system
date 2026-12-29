# Digital Twin dựa trên cùng firmware

| Phép kiểm | Bằng chứng định lượng | Phạm vi |
|---|---|---|
| Adapter Phase 1A | 4 timestamp khớp từ cùng một C++ binary | Parity của adapter với mã chung |
| Phase 3 | 92 frame trong 6 fixture, 73/73 khớp trong 5 ca không phân đoạn, 14 cạnh và 11 hold/boot | Host and simulation parity |
| Phase 4 | 81 frame trong 5 fixture, thêm 8 dòng chuyển còn thiếu của Phase 3, 243/243 đối chiếu advisory | Guard trong harness, gồm phân biệt Flame và timer |
| Phase 5 | 50 frame, bơm ON đúng 30.000 ms theo clock ảo, RESET bị từ chối với DHT stale và thiếu xác minh, 200 đối chiếu | Host logic |
| Phase 6A–7 | Replay một ca gas, ca Flame lưu lịch sử, ba biến thể AUTO suppression, bốn projection T/RH Mendeley | Replay lịch sử và dữ liệu công khai, phase alignment hạn chế |
| Phase 8 | 150 tổ hợp frame/advisory từ trace cutoff và RESET, 9 frame fixture mới xác định được DHT stale | Kiểm tách đường advisory |
| Phần cứng đã ghép | 15/15 frame MQTT bình thường khớp cờ; hồ sơ khác có 42/44 cửa sổ ghép được | Đo tại trạng thái gần ổn định, chưa có timing chuyển trạng thái vật lý |

Twin C++ dùng mã điều khiển chung, stubs cho ADC/GPIO/NVS, clock ảo, trace JSON qua adapter. Ma trận TWIN_COVERAGE_FINAL.csv hợp nhất 33 dòng điều kiện, giữ mức Phase 3/4/5 thay vì cộng trùng. Kết quả đó chưa là coverage từng dòng của 141 rule. Phase 9 chỉ đọc lại chứng từ, giữ physical parity của relay/cutoff/reset ở BLOCKED. [Bảng coverage](../phase-9/TWIN_COVERAGE_FINAL.csv) · [Parity thật](../../audit/hardware-acceptance/DIGITAL_TWIN_PHYSICAL_PARITY_REPORT.md)

## Mô phỏng nhiều thiết bị và kiểm chứng advisory

Các kết quả 1/5/20/100 thiết bị được kế thừa từ Phase 1A. Đơn vị mô phỏng là thiết bị ảo với kết nối và input độc lập. Khi tái lập, ghi nguồn clock, đơn vị trace, tập guard đã chạy và cờ tác động khớp. Tầng advisory đã được kiểm đối chiếu trong harness và không có quyền điều khiển ESP32. [Multi-device](../../audit/phase-1a/MULTI_DEVICE_SIMULATION_REPORT.md)
