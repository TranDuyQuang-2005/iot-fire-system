# Thực nghiệm Phase 2B

1. Đóng băng raw manifest, rule commit, split, label provenance và định nghĩa onset/censoring. Ngưỡng xác minh trên validation. Bố trí Rule only, AI only và Rule + AI trong đánh giá offline.
2. Dùng precision, recall, F1, PR-AUC, ROC-AUC khi lớp phù hợp, FPR/FNR, confusion matrix và false alerts/giờ. Đo lead time đến onset độc lập, lệch thời gian, inference latency phân vị, CPU và RAM. Báo từng nguồn, scenario và điều kiện môi trường. Ghi CI nhóm theo incident hoặc thiết bị.
3. Fault tolerance ghi số phát, nhận và unique, tỷ lệ loss/duplicate, recovery, command consistency và storage overhead. Twin ghi agreement trạng thái, transition, output, time deviation, reproducibility, rule coverage và fault reproduction.
4. Giữ Rule V3 giữ quyền an toàn trong nhánh hybrid. Khóa ground truth do rule sinh khỏi phép so cháy thực. Báo pseudo-label metrics riêng. Trường hợp thiếu nhãn, thực hiện quality/engineering bench và hoãn kết luận model.
