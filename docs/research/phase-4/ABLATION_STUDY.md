# Ablation Phase 4

- Bỏ yêu cầu đủ bốn nhóm (V4 sang V5) nâng coverage phối hợp từ 0% lên 100%. V5 vẫn bỏ sót ba fire và báo nhầm sáu nuisance.
- Temporal aggregation (V5 sang V6) trên dữ liệu sạch giảm FN từ 2 còn 1 với FP cùng bằng 8. Khi phối hợp lỗi, cả hai cùng F1 0,609 và coverage 100%.
- Hiệu chỉnh V2 sang V3 giảm Brier sạch từ 0,281 xuống 0,259 và FP từ 10 xuống 3, đồng thời tăng FN từ 0 lên 5. Hai bản có ngưỡng vận hành riêng, nên hiệu ứng này là kết quả toàn cấu hình.
- Dưới mất CO riêng, V5 có F1 0,583 và vẫn chấm đủ 20 lượt. Khi tín hiệu PID bị làm hằng, F1 V5 là 0,667. Một số lỗi mô phỏng tình cờ cải thiện điểm trên tập nhỏ, không đủ để suy ra lợi ích từ việc thiếu cảm biến.
- Kết quả Phase 3 G1–G4 và Phase 4 EN‑54 thuộc hai miền đặc trưng, cách tính PR khác một phần. So trong từng protocol, không trừ trực tiếp hai kết quả để tuyên bố tăng hiệu năng.
