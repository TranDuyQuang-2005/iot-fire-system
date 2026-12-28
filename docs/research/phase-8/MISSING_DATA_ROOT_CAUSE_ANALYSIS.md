# Vì sao Phase 7 trả UNKNOWN

Chẩn đoán theo bảy lượt, mỗi lượt có chín node × mười kênh. Ở mốc sạch 620/630 tổ hợp có baseline đủ, 0 dưới ba mẫu gần và 0 quá cũ. Thiếu nền không phải nguyên nhân chính của lỗi bao phủ Phase 7.

| Kịch bản tại +120 giây | Baseline đủ | Node–kênh dưới 3 mẫu trong cửa sổ Phase 7 | Node–kênh quá 20 giây tuổi hoặc vắng | Tổng kênh qua gate Phase 8 |
|---|---:|---:|---:|---:|
| Clean | 620 | 0 | 0 | 70 |
| Burst mất tick +80 đến +120 | 620 | 630 | 630 | 0 |
| Trễ/đảo thứ tự | 620 | 0 | 630 | 70 |
| Kết hợp | 434 | 630 | 630 | 0 |

Ở kịch bản trễ, số gói cuối cửa sổ vẫn đủ trên mỗi node–kênh, nhưng mẫu mới nhất đến được có tuổi trên 20 giây. Gate freshness loại toàn bộ kênh, sau đó gate tối thiểu hai modality làm quyết định UNKNOWN. Ở burst loss, vừa mất support trong cửa sổ 60 giây vừa có tuổi thực đến 50 giây. Cửa sổ 120 giây có support xa hơn nhưng cap 40 giây vẫn bắt abstain. Trong lỗi kết hợp, thiếu PM làm giảm cả baseline khả dụng và modality. Việc gói tới ngoài thứ tự không cho đọc gói chưa tới deadline, đánh giá lại theo source–arrival đã biết. Không báo hồi phục bằng gói lịch sử khi tuổi vượt ngưỡng.

Bảng 28 tổ hợp lượt–lỗi MISSING_CAUSE.csv trong gói cho phép đối chiếu từng trường. [Fallback](FALLBACK_METHOD.md)
