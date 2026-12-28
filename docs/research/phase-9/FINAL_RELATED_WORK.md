# Related work và khoảng trống

| Nguồn | Liên hệ với đề tài |
|---|---|
| Solórzano và cộng sự (2022), mảng khí đa biến | Cơ sở EN‑54 cho kiểm định campaign và phương pháp hiệu chuẩn theo nguồn. Bài hiện tại giữ mSeconds ở trạng thái chưa giải quyết. |
| Cleary, NIST TN1947 và FR4019 | Giao thức cháy/nhiễu và báo động trong thí nghiệm. Kế thừa split và mốc thao tác độc lập có sẵn. |
| Vorwerk và cộng sự (2023) | Node phân bố trong một phòng EN54. Phân biệt trễ theo mốc bắt đầu thử với trễ cháy vật lý và tách node khỏi đơn vị chia. |
| Neverova và cộng sự (2016), ModDrop | Tham chiếu nghiên cứu mất modality, dùng để xây câu hỏi ablation và độ tin cậy từng kênh. |
| Geifman và El-Yaniv (2017); Ovadia và cộng sự (2019) | Risk–coverage và uncertainty dưới domain shift. Giữ UNKNOWN và báo cáo cả miss/false-positive. |
| Saltzer, Reed và Clark (1984) | Xác nhận end-to-end và dedup ở tầng nhận. Giải thích khác biệt giữa commit, ACK và freshness của AI. |
| Presti và cộng sự (2025) | Digital Twin trong Renode với STM32/radio. Công việc An Tâm tập trung runner C++ chung và đối chiếu output/guard. |

Khoảng trống được khảo sát là tương tác giữa telemetry còn mới, feature còn khả dụng và đường advisory tách khỏi safety. Thực nghiệm ghép cùng run/endpoint làm rõ điều kiện có lợi và trường hợp phản ví dụ. Chưa có chứng cứ để tuyên bố ưu thế ngoài các scope đã kiểm.

[Bài Solórzano](https://doi.org/10.1016/j.snb.2021.130961) · [NIST TN1947](https://doi.org/10.18434/T4530X) · [FR4019](https://www.nist.gov/el/nist-report-test-fr-4019) · [Bài Vorwerk](https://doi.org/10.3390/fire6080323) · [ModDrop](https://doi.org/10.1109/TPAMI.2015.2461544) · [Selective Classification](https://proceedings.neurips.cc/paper_files/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html) · [Uncertainty under shift](https://proceedings.neurips.cc/paper_files/paper/2019/hash/8558cb408c1d76621371888657d2eb1d-Abstract.html) · [End-to-End Arguments](https://doi.org/10.1145/357401.357402) · [Presti](https://doi.org/10.1109/INDUSCON66435.2025.11241484)
