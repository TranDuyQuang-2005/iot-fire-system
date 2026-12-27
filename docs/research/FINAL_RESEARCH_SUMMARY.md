# Tổng kết Phase 2B–3

Phase 2B xác nhận lại giới hạn chất lượng MQ-2 trên một ESP32, thiết lập evaluation theo group và thêm ablation có tính coverage. RF đạt F1 0,762 và PR-AUC 0,820 trên sạch ở 120 giây trong benchmark thăm dò. Hybrid đầy đủ có F1 0,655 sạch và coverage 0% khi phối hợp lỗi. Chưa có bằng chứng hiệu quả dự báo sớm.

Phase 2C thêm sáu scenario và 92 frame, trong đó 73 frame so trực tiếp đều trùng. Phase 2D định lượng mất, trùng, ACK, recovery và queue pressure trên 36 tổ hợp cô lập. Phase 3 minh họa trace advisory có 14 frame giữ nguyên output rule. Kết quả mới phân biệt rõ nguồn tham chiếu, benchmark thăm dò, phép mô phỏng và parity phần cứng kế thừa.

Đọc [tái lập](EXPERIMENT_REPRODUCIBILITY.md), [registry](RESEARCH_TASK_REGISTRY.csv), [giới hạn](RESEARCH_LIMITATIONS.md) và [lộ trình](NEXT_PHASE_ROADMAP.md).
