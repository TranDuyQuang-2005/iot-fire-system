# Related Work và khoảng trống

| Công trình | Bằng chứng liên quan | Câu hỏi của Phase 4 |
|---|---|---|
| Solórzano và cộng sự, Sensors and Actuators B, 2022 | Mảng gas EN‑54 với baseline đa biến và kiểm sau thay đổi campaign | Đo độc lập theo campaign, báo hỏng dữ liệu và coverage |
| Guo và cộng sự, ICML 2017 | Hiệu chỉnh điểm xác suất, nhấn mạnh đánh giá calibration | Sigmoid nhỏ fit riêng trên dataset sensor, báo Brier và bảng bin |
| Geifman và El‑Yaniv, NeurIPS 2017 | Selective classification và đường risk–coverage | Đo cả rủi ro nhóm được dự báo và nhóm bị từ chối |
| Neverova và cộng sự, IEEE TPAMI | ModDrop để xử lý dữ liệu đa phương thức bị thiếu | So expert theo kênh với gate toàn cục trên các lỗi ghép cặp |
| Saltzer, Reed và Clark, ACM TOCS 1984 | End-to-end và vị trí của ACK, chống trùng, phục hồi | Đo ảnh hưởng của commit và ACK đối với dữ liệu tới thời điểm chấm AI |
| Presti và cộng sự, IEEE INDUSCON 2025 | Twin mô phỏng vi điều khiển và radio chạy firmware | Đối chiếu guard bằng cùng C++ trong harness và ghi riêng giới hạn vật lý |

- [Solórzano và cộng sự](https://doi.org/10.1016/j.snb.2021.130961).
- [Guo và cộng sự, PMLR](https://proceedings.mlr.press/v70/guo17a.html).
- [Geifman và El‑Yaniv, NeurIPS](https://proceedings.neurips.cc/paper_files/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html).
- [Neverova và cộng sự](https://doi.org/10.1109/TPAMI.2015.2461544).
- [Saltzer, Reed và Clark](https://doi.org/10.1145/357401.357402).
- [Presti và cộng sự](https://doi.org/10.1109/INDUSCON66435.2025.11241484).

Khoảng trống trong dự án là phép thử có control từ transport đến quyết định AI và bằng chứng guard V3 khi fault đồng thời. Phase 4 bổ sung cả hai trong môi trường mô phỏng. Phần đo hiện trường cần đồng hồ, nhãn vật lý và fixture thực đã nghiệm thu.
