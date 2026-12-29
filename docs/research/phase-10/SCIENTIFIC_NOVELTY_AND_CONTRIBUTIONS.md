# Đóng góp và đối chiếu học thuật

| Đóng góp tích hợp | Công trình đã có | Bằng chứng và phạm vi |
|---|---|---|
| Runner dùng chung logic firmware và đối chiếu guard, state, cờ tải | Presti và cộng sự trình bày Digital Twin trong môi trường Renode | 73/73 frame host đã căn chỉnh và cutoff 30.000 ms theo clock ảo. |
| Tách commit, ACK, watermark và hạn suy luận trong cùng trace | Saltzer, Reed và Clark trình bày lập luận end-to-end, gồm kiểm ở tầng cuối | Từ 27/33 lên 33/33 commit trong một fixture. FR4019 và Mendeley minh hoạ commit thêm có thể vẫn quá hạn. |
| Advisory dùng quality gate và trạng thái UNKNOWN | Vorwerk và cộng sự phân loại từ node đa cảm biến; Geifman và El-Yaniv nghiên cứu dự đoán có lựa chọn từ chối | COMMON_SENSOR F1 0,889, coverage 7/7 khi trễ và UNKNOWN 7/7 khi mất gói dài trên tập thăm dò. |

Tính mới đề xuất nằm ở quy trình ghép logic firmware, sự kiện chịu lỗi và quyết định có hạn thời gian trong cùng phép đối chiếu. Bảng ghi phạm vi của các công trình được đối chiếu và chỉ tiêu nội bộ. Kết luận về ưu tiên học thuật tuyệt đối cần tổng quan hệ thống rộng hơn. Chỉ tiêu phát hiện cháy sớm trên An Tâm cần cohort có nhãn độc lập.

[Digital Twin trong Renode](https://doi.org/10.1109/INDUSCON66435.2025.11241484) · [End-to-End Arguments](https://doi.org/10.1145/357401.357402) · [Bài Vorwerk](https://doi.org/10.3390/fire6080323) · [SelectiveNet](https://proceedings.mlr.press/v97/geifman19a.html) · [NIST SP 965](https://doi.org/10.6028/NIST.SP.965) · [Đối chiếu Phase 9](../phase-9/FINAL_RELATED_WORK.md)
