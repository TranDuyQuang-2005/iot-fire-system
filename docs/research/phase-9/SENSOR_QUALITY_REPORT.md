# Sensor quality

Supabase đọc các frame mới và nhận được dữ liệu DHT được firmware báo OK. Cờ Flame false, MQ‑2 AO chạm 4095 trong cửa sổ thụ động. Không suy lỗi sensor từ một window hoặc giá trị ở rail. DO có GPIO35 và Serial, thiếu trong telemetry hiện hành. Không đọc DO bằng cách mở COM7 không kiểm soát reset.

V4 giữ 5.675 frame, trong đó 5.672 ở mã cực đại 4095. Ba frame 158, 153, 159 trong một lượt gas do chủ dự án xác nhận. Đây là bằng chứng có phản ứng AO tại lượt đó, chưa có hiệu chuẩn, chuẩn đo nồng độ hay ca cháy. Kẹt tín hiệu và ADC ở rail có thể trông giống nhau nếu thiếu đối chiếu. Dữ liệu nạp mô hình cần freshness, provenance và mask riêng. [Chẩn đoán MQ‑2](../../audit/smart-connectivity-real-device/MQ2_DIAGNOSTICS.md) · [V4](../phase-6c/AN_TAM_REAL_V4_DATASET_CARD.md)
