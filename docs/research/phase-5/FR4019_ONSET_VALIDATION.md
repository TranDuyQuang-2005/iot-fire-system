# Mốc tác nghiệp và onset FR4019

Đối chiếu bảng FR4019 với mục 6 và chú thích hình trong bản TN 1455‑1 sửa năm 2008. Số hình trong bảng FR4019 thuộc bản cũ. `GROUND_TRUTH_REGISTRY.csv` ghi cả pilot bốn workbook và cohort Phase 5 tám workbook mới. [FR4019](https://www.nist.gov/el/nist-report-test-fr-4019) · [TN 1455‑1 bản 2008](https://www.nist.gov/system/files/documents/2017/04/28/NIST_TN_1455-1_Feb2008.pdf)

- **MHN06/22.** Bật toaster tại 0 giây, tắt tại 240/255 giây. Hai lượt là nuisance, không có nhãn onset cháy.
- **MHN40.** Cấp điện igniter tại 0 giây. Tác giả ghi chuyển thành flaming tại 798 giây ở hình 182. Mốc này thích hợp để gắn cờ chuyển chế độ cháy trong một nghiên cứu riêng. Chưa biết giây bắt đầu smolder.
- **MHN41.** Cấp điện tại 0 giây. Thử dừng khoảng 800 giây theo đoạn văn bản. Chưa biết giây bắt đầu hoặc kết thúc smolder.
- **MHN44/MHN46.** Hình 180 ghi cấp điện hotplate tại 0. Hình 178 ghi bắt đầu chuỗi đánh lửa bấc tại 30 giây. Đây là mốc can thiệp. Không có timestamp quan sát độc lập của lần đầu vật liệu cháy được căn từng mẫu.
- **MHN43.** FR4019 và đoạn mô tả lần ba ghi fan off, trong khi chú thích hình 184 của bản sửa ghi fan on. Giữ nhãn thí nghiệm foam, loại biến fan khỏi model và không phân tầng theo fan.

Sensor response và thời gian alarm threshold là kết quả của thiết bị hoặc phép đo. Không dùng chúng làm onset của model. Tám lượt mới được chấm theo nhãn điều kiện fire/nuisance, tại 120 giây trên đồng hồ Instruments công bố. Pilot Phase 4 không tham gia fit, tuning hay chấm Phase 5.
