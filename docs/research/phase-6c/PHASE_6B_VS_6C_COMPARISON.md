# Phase 6B và 6C

| Nội dung | Phase 6B | Phase 6C |
|---|---|---|
| Incident | 34 cụm, 1 chủ dự án xác nhận, 33 chờ duyệt | 33 có bằng chứng hệ thống, 30 đề xuất hiện tượng, 3 hiện tượng UNKNOWN. Giữ một lượt thử có xác nhận. |
| Dataset | V3 frame V2 + annotation thủ công | V4 frame V3 nguyên byte + observation/inference/confirmation riêng, nhóm và đặc trưng temporal |
| Data leakage | Sáu block chồng cửa sổ | Sáu block được giữ, bổ sung 21 nhóm mô tả trên 34 cụm |
| Public benchmark | UCI 309 phân biệt pha giải phóng khí trên 36 lượt | UCI 270 phân biệt sáu khí có drift trên 4.364 phép đo trong 3 batch. UCI 309 là so sánh định tính về mất kênh. |
| Giới hạn | Không đủ ground truth cháy An Tâm | Tiếp tục BLOCKED. Thử thêm độ nhạy MQ‑2 và lỗi sensor trên host. |
| Mendeley | Tệp chính thức 403 | Xác minh qua Edge và CLI, vẫn 403, cập nhật metadata v2 và phạm vi phân tích sau tải. |

Hai benchmark UCI dùng biến đích, cảm biến, phân bổ và số lớp khác nhau. Tránh xếp hạng 0,866 của Phase 6B với 0,407 của Phase 6C như một thay đổi độ chính xác trên cùng nhiệm vụ.
