# An Tâm IoT Fire System · Phase 0B

Đồng bộ **32 °C bật làm mát, 30 °C thoát HOT**. Giữ các ngưỡng cháy và giới hạn bơm 30 s. P0 tái hiện 5, đóng 3, còn mở 2. P1 tái hiện 11, đóng 9, còn mở 2.

| Mục | Kết quả |
| --- | --- |
| Rule gốc cập nhật / rule mới | 70 / 4 |
| Test mới / hồi quy / kế thừa | 35 / 113 / 6 |
| Blocked / chưa xác minh / chờ chính sách | 2 / 4 / 2 |
| Arduino CLI | BUILD_OK |
| PlatformIO chuẩn | BLOCKED |
| PlatformIO tương thích | BUILD_OK |

Nhánh cục bộ `fix/an-tam-rule-reliability`, checkout QA `0e1c9ee29752017dcdf23a65ccde9214065a8b62` trên audit `fa07a40d516af7780dfe508dd37741216409b049`. Commit code `f8b2e05cd838023571e3a330ac94cad01d14cf5c`. Working tree chính `E:/iot-fire-system` và 10 tệp audit gốc vẫn được bảo toàn.

[Phát hiện](P0_P1_FIX_REPORT.md) · [Changelog](RULE_CHANGELOG.md) · [Test Registry](TEST_REGISTRY.csv) · [Build và parity](FIRMWARE_PARITY_REPORT.md) · [Baseline V2](RULE_BASELINE_V2.json) · [Việc còn mở](REMAINING_ISSUES.md)

Có thể bắt đầu Digital Twin mô phỏng và thiết kế Multi-device. Chưa đủ điều kiện nghiệm thu trên nhiều ESP32 thật hoặc rollout. Giải quyết các mục F02, F05, F11, F16 và kiểm thử bench trước các bước đó. Không flash, deploy, gửi lệnh tới thiết bị thật hoặc sửa DB đang vận hành. Kết quả nguyên mẫu không phải kiểm định an toàn PCCC.
