# Cảm biến nào có đóng góp lớn

Có hai nguồn bằng chứng. Ablation Phase 7 giảm Hybrid full từ 4/4 xuống 2/4 fire khi bỏ PM. Phase 8 cùng roster và endpoint, candidate adaptive hybrid giảm từ 4/4 xuống 3/4, đồng thời báo một nuisance trong cả hai điều kiện. Mức giảm điểm F1 lần lượt là 0,333 và 0,139. Bỏ PM của mô hình full vẫn để lại khí, UV và VOC, khác cấu hình T/RH hoặc An Tâm.

Phép hoán vị riêng trên tám lượt train, 30 hoán vị mỗi kênh, so median thay đổi Brier thăm dò. Nhóm PM tăng khoảng 0,124, nhóm khí 0,125, nhiệt/ẩm 0,067, VOC raw 0,0015 và UV gần 0. H₂ có độ nhạy đơn kênh lớn nhất khoảng 0,123. RH khoảng 0,011, nhiệt độ 0,0011, CO 0,0009 và CO₂ 0,0012. Phép thay đồng thời spread, trend và persistence tăng khoảng 0,125. Spearman delta nhiệt–ẩm khoảng −0,78 trên tám anchor, cần hiểu phụ thuộc này trước khi coi từng kênh là bằng chứng độc lập.

Các phân vị hoán vị rộng, mô hình đánh giá lại train và kênh có tương quan. Số liệu giúp định vị đặc trưng đang được sử dụng; không chứng minh thêm cảm biến sẽ làm giảm báo nhầm ngoài phòng thử. [Ablation](FEATURE_ABLATION_STUDY.md)
