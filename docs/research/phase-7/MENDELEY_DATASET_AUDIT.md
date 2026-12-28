# Kiểm toán dữ liệu Mendeley

Hai CSV từ Downloads được xác minh trước và sau khi sao chép vào thư mục dataset nghiên cứu trên ổ E. Cả hai khớp kích thước và SHA‑256 của nhà xuất bản. Tệp nguồn trên Downloads được giữ nguyên.

| Thuộc tính | CSV gốc | CSV curated |
|---|---:|---:|
| Kích thước byte | 44.149.547 | 52.891.092 |
| Số dòng dữ liệu | 305.304 | 304.920 |
| Số cột trong header, gồm thời gian và node | 19 | 24 |
| Node vật lý | 9 | 9 |
| Ô thiếu / dòng trùng / khóa node–thời gian trùng | 0 / 0 / 0 | 0 / 0 / 0 |
| Khoảng đo median theo node | 10,001 s | 10,000 s |
| Khoảng lớn nhất theo node | 361,310 s | 10,000 s |
| Khoảng trên 20 giây theo node | 35 | 0 |

CSV gốc có thời gian UTC với phần dưới giây, từ 04/07/2022 14:10:54 đến 08/07/2022 12:29:11 UTC. Bài báo cho biết InfluxDB gán timestamp khi ghi, nên đây là thời gian lưu nhận, chưa xác minh là giờ sensor lấy mẫu. Curated có lưới UTC 10 giây hoàn chỉnh, từ 04/07 14:10:50 đến 08/07 12:17:20 UTC. Các mốc UTC+7 có thể lấy bằng cộng 7 giờ. Tần suất danh nghĩa 0,1 Hz. Chín node 0008–0016 quan sát cùng một phòng EN54, ở nhiều vị trí và độ cao. Đây là một site.

| Kênh | Đơn vị / ghi chú |
|---|---|
| Temperature_Room, Humidity_Room | °C, % RH |
| CO2_Room, CO_Room, H2_Room | ppm |
| PM05, PM10, PM25, PM40, PM100, PM_Total_Room | mật độ số hạt, cm⁻³. Giữ tên bin CSV vì tên rút gọn và diễn giải kích thước trong bài không đồng nhất. |
| PM_Room_Typical_Size | µm |
| UV_Room | số photon/đếm UV, khác cờ Flame digital |
| VOC_Room_RAW | A.U., tín hiệu điện cảm biến |
| VOC_Room | chỉ có ở curated, thang 1–500 quan sát được. Không xác nhận hiệu chuẩn ppm. |

Giá trị CO và H₂ âm xuất hiện nhiều ở vùng nền, ví dụ raw có 112.589 CO âm và 60.343 H₂ âm. Duy trì giá trị ký dấu trong benchmark, xem là số đọc có thể lệch nền, không diễn giải là nồng độ vật lý âm. UV raw bằng 0 ở 293.748 dòng và PM cỡ lớn rất thưa. VOC_Room curated chạm đúng 500 ở 5.734 dòng. Chưa có mã chất lượng để quyết định là trần phần cứng; kênh này không vào model. Không tìm thấy giá trị RH ngoài 0–100, PM hoặc UV âm. Báo cáo max, số mẫu lặp và cấu hình kênh nằm trong AUDIT_SUMMARY.json.

Số đoạn, sai lệch giữa hai phiên bản và tình trạng mốc cháy được ghi riêng. [Đối chiếu phiên bản](DATASET_VERSION_OVERLAP_REPORT.md) · [Bài báo và các bảng cảm biến](https://doi.org/10.3390/fire6080323)
