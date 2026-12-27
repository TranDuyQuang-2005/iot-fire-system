# Đánh giá cảnh báo sớm

Trạng thái BLOCKED cho lead time, detection delay tương đối onset và tỷ lệ cảnh báo trước onset. Counter trong dữ liệu benchmark là thời gian của chuỗi theo tài liệu gốc. Chưa có mốc bắt đầu cháy vật lý độc lập, căn theo mỗi lượt và đã khóa để chấm. Không gán giá trị zero, ước lượng từ tín hiệu đầu vào hay lấy thời điểm firmware chuyển FIRE để thay nhãn.

Protocol khi có nguồn đủ điều kiện:

1. Khóa nguồn, mốc onset, độ không chắc của đồng hồ và nhóm thí nghiệm trước khi chạy.
2. Chốt một rule báo liên tiếp và threshold từ validation. Dùng đúng bản ghi có mặt tại thời điểm quyết định.
3. Từ advisory đủ điều kiện đầu tiên và onset, đo lead hoặc delay trên từng run. Báo số bỏ sót và số abstain với mẫu số đầy đủ. Nuisance theo lượt hoặc giờ khi biết rõ thời lượng giám sát.
4. Báo phân phối theo incident/site với tỷ lệ trước onset. Giữ trạng thái UNKNOWN nếu lệch đồng hồ vượt khoảng sai số cho phép.
