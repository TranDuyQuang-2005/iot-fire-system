# Kết quả kế thừa

Đã kiểm cả CRC ZIP và checksum từng file của bàn giao Phase 2B–3 và Phase 4. Main gốc `d02a365a8cefa2496c22d6c2773c857c0c7887a4` khớp GitHub trước khi tạo worktree.

| Dòng bằng chứng | Kết quả nguồn |
|---|---|
| NIST | G1–G4 72 lượt. G5 18 lượt đã chạy từ trước, vẫn đóng đối với Phase 5. |
| EN‑54 Phase 4 | 98 lượt, 727.138 dòng. Large Scale 3 có 20 lượt phân tích chính. V5 đã đăng ký, F1 0,615, AP 0,773, FP 8/10, FN 2/10. V6 không được chọn lại. Small Scale 33 UNKNOWN. |
| An Tâm thực | Toàn bộ 749 quan sát mới nhất có MQ‑2 AO=4095. Chất lượng và ablation không nhãn đã lưu tại Phase 3–4. |
| Giao nhận Phase 4 | 126 thử nghiệm queue. Trên EN‑54 lỗi phối hợp, send-once/FIFO/giữ chỗ 1.620/2.000/2.000 gói đúng hạn, V5 F1 0,522/0,750/0,609. |
| Twin Phase 4 | 81 frame tái lập, thêm tám mục chuyển trạng thái host, 243/243 đối chiếu đường tư vấn. HW‑01–06 chưa đủ điều kiện an toàn. |

Hai checkpoint lưu ngoài code. SHA‑256 ZIP Phase 2B–3 `4017904e1e7b7949622310bc84ddb2c12d7e9d10b6deea1bf5f210026b887736`. SHA‑256 ZIP Phase 4 `c2fd4face388e914a827653bf9d249d46f7ed8875e4919a01a7641e18e5ad2e9`. Không đổi metric đã công bố.
