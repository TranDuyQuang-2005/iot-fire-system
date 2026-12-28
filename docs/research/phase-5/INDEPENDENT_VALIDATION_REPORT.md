# Kiểm định chuyển nguồn TN1947 → FR4019

Cohort cố định tám lượt FR4019 chưa dùng cho fit, preprocessing hay tuning. Gồm bốn incipient và bốn nuisance, cùng một manufactured home. Nhãn điều kiện lấy từ mô tả tác giả. Test là pilot độc lập theo nguồn dữ liệu và site đích đơn, chưa đo tổng quát hóa qua nhiều site.

| Phương pháp | F1 sạch | AP sạch | PR-AUC hình thang sạch | FP/4 | FN/4 | F1 lỗi phối hợp | Coverage phối hợp |
|---|---:|---:|---:|---:|---:|---:|---:|
| Thermal proxy | 0,727 | 0,501 | 0,417 | 3 | 0 | 0,444 | 100% |
| Thermal RF | 0,667 | 1,000 | 1,000 | 4 | 0 | 0,667 | 100% |
| Đối chứng kiểu V5 | 0,667 | 0,875 | 0,866 | 2 | 1 | 0,000 | 100% |
| Phase 5 đã khóa | 0,500 | 0,775 | 0,754 | 2 | 2 | 0,000 | 100% |

RF xếp hạng sạch hoàn hảo trên tám lượt nhưng ngưỡng chuyển nguồn báo cả bốn nuisance. Cấu hình Phase 5 có Brier sạch 0,273, so với 0,254 của đối chứng kiểu V5. Với lỗi phối hợp, Brier lần lượt 0,277 và 0,402, trong khi cả hai bỏ sót cả bốn fire. Không có dấu hiệu cải thiện ổn định đồng thời về cảnh báo giả và bỏ sót.

Chênh F1 sạch Phase 5 trừ RF = **−0,167**, khoảng paired bootstrap **−0,667 đến +0,190**. Với lỗi phối hợp, RF báo dương cả tám và Phase 5 cho cả tám NO_ALERT. Bootstrap theo lớp suy biến trong trường hợp này do tất cả run trong mỗi lớp có cùng quyết định. Mức tin cậy hiệu quả hiện trường vẫn thiếu. [Bảng chính](CROSS_DOMAIN_BENCHMARK.csv)
