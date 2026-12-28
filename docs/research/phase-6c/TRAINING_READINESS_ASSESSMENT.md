# Training readiness Phase 6C

| Nguồn | Mức sẵn sàng | Phạm vi |
|---|---|---|
| AN_TAM_REAL_V4 | BLOCKED cho supervised fire | 1 lượt gas chủ dự án xác nhận, 0 ca cháy độc lập, 0 negative exposure xác minh, 0 trường hợp train/test hợp lệ. 21 nhóm mô tả và sáu block chồng dữ liệu dùng cho kiểm soát nhóm. |
| UCI 309 | Kế thừa Phase 6B | 36 lượt test theo cấu hình khí trong wind tunnel. Kết quả nội miền giải phóng khí. |
| UCI 270 | Đủ cho kiểm định nội miền có drift | Sáu nhãn chất được chỉ định bởi bố trí thí nghiệm, 13.910 phép đo trong 10 batch. Test giữ riêng ba batch cuối với 4.364 phép đo. Chỉ khảo sát phân lớp khí, thiếu âm nền và onset. |
| Mendeley v1/v2 | BLOCKED | Chính thức trả 403. Metadata nhiều node, fire và nuisance chưa đối chiếu byte. |
| Nazir | BLOCKED về CSV, ứng viên dương có thời gian | 8 CSV được liệt kê qua folder. Thiếu tập âm và chưa kiểm được clock. |
| NIST TN1947 | Kế thừa | Benchmark nguồn cháy/nhiễu đã khóa tại Phase 5. |
| EN‑54 | Kế thừa | Giữ phạm vi đã được timestamp audit. EN‑54 Small còn câu hỏi mSeconds. |
| FR4019 | Kế thừa | Kiểm định chuyển nguồn lịch sử, các tập test đã mở. |
| UCI 361 | Chưa đủ dữ liệu tải | Năm thiết bị đo lặp là ứng viên nghiên cứu hiệu chuẩn tại nguồn. |

Không có cặp nguồn An Tâm và UCI đo chung cùng một sự kiện để xác minh ánh xạ ADC với conductance/resistance. Cần phân tách các lớp ground truth vật lý với phân loại log của firmware. Giữ cảnh báo sớm ngoài phạm vi khi chưa có timestamp độc lập và feature causal.
