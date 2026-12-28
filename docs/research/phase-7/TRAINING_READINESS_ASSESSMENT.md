# Sẵn sàng huấn luyện và kiểm định

| Bài toán | Kết luận |
|---|---|
| Fire/nuisance trong phòng Mendeley | Đủ cho pilot. 19 lượt curated có dữ liệu thô và nhãn điều kiện. Chia 8 train (6 fire, 2 nuisance), 4 validation (2/2), 7 test (4/3). |
| Đánh giá sang site chưa thấy | Chưa đủ. Toàn bộ chín node thuộc cùng phòng. Bỏ node là phép thử độ phủ quan sát trong phòng. |
| Dự báo cháy trước onset và lead time vật lý | Chưa đủ chuẩn đối chiếu onset độc lập theo trial. |
| AN_TAM_REAL_V4 supervised fire | Chưa đủ. Kế thừa một thử nghiệm gas do người dùng xác nhận, không có cohort dương/âm fire độc lập. |
| UCI 309 và 270 | Kế thừa bài toán khí/độ trôi. Không có lớp cháy tương ứng và không có hiệu chuẩn sang An Tâm. |
| NIST TN1947, EN‑54 và FR4019 | Kế thừa benchmark đã khóa. Chỉ kiểm tính tương thích giao thức cho câu hỏi mới. |

Dùng Random Forest, Logistic, Rule proxy và hai biến thể Hybrid ở quy mô vừa với số lượt. Fit 64 cửa sổ trên tám lượt, trọng số lượt–lớp làm giảm ưu thế lặp cửa sổ. Bốn anchor validation đủ để đệm hiệu chuẩn có regularization, chưa đủ chứng minh mô hình đã được hiệu chuẩn tốt. Sáu hoặc bảy node, hoặc hàng trăm nghìn frame, không thay thế số lượt độc lập.
