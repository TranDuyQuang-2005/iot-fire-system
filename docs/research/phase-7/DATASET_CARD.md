# Dataset card Phase 7

Indoor Fire Dataset with Distributed Multi-Sensor Nodes, Pascal Vorwerk và cộng sự. Bản sao CSV gốc và curated có hash đã kiểm, lưu cục bộ trên ổ E. Giấy phép CC BY 4.0 theo deposit. Các mức lấy mẫu và trace thuộc một phòng EN54, không mô tả nhiều nhà hoặc nhiều site.

- **Đơn vị độc lập để chia** là lượt đã phân đoạn từ nhãn experiment theo fleet, phân biệt scenario và mã lần lặp. Chín node và hai representation của một lượt có cùng role.
- **Độ phủ benchmark** gồm 19 lượt có annotation curated đối chiếu được, 12 fire và 7 nuisance. Một đoạn Cable chỉ nằm trong CSV gốc bị giữ ngoài.
- **Feature** dùng timestamp nhận bản gốc, bins đóng bên phải 10 giây, cửa sổ trailing 60 giây, nền trước lượt và nhóm kênh nhiệt/ẩm, khí, PM, UV và VOC raw. Không dùng sensor ID như feature phân lớp.
- **Mục đích** là thí điểm phân lớp fire/nuisance và stress-test mất cảm biến/lỗi gói. Cảnh báo thời gian chỉ được báo so với mốc dataset. Mô hình và fixture là artifact nghiên cứu offline.
- **Độ chính xác theo đơn vị**. Cùng một thử nghiệm có nhiều node và frame. Không dùng 305.304 hàng làm cỡ mẫu kiểm định. Test giữ riêng 7 lượt và một site.

[Deposit CC BY 4.0](https://data.mendeley.com/datasets/npk2zcm85h/2) · [Bài báo](https://doi.org/10.3390/fire6080323)
