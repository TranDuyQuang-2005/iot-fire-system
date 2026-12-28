# FR4019, đối chiếu bốn workbook

Danh mục FR4019 liên kết MHN06/22 với thử bánh mì nướng và MHN40/41 với foam PU cháy âm ỉ có kiểm soát. Dùng bản TN 1455‑1 sửa năm 2008 để căn ý nghĩa đồng hồ. Số hình trên dashboard FR4019 thuộc bản cũ. Sau đối chiếu mô tả và thứ tự thử, hình tương ứng trong bản 2008 là 147, 149, 182 và 183. [FR4019](https://www.nist.gov/el/nist-report-test-fr-4019) · [TN 1455‑1 bản 2008](https://www.nist.gov/system/files/documents/2017/04/28/NIST_TN_1455-1_Feb2008.pdf)

| Lượt | Nhiệt Instruments | CO vị trí A | Velocity u1 | Mốc tác nghiệp tài liệu |
|---|---|---|---|---|
| MHN06 | −60 s, bước 1 s | −120 s, bước 2 s | −105 s, bước 0,2 s | Bật toaster ở 0, tắt 240 s |
| MHN22 | −60 s, bước 1 s | −100 s, bước 2 s | −1.140 s, bước 0,2 s | Bật toaster ở 0, tắt 255 s |
| MHN40 | −60 s, bước 1 s | −120 s, bước 2 s | −225 s, bước 0,1 s | Cấp điện igniter ở 0, quan sát chuyển thành ngọn lửa tại 798 s |
| MHN41 | −60 s, bước 1 s | −120 s, bước 2 s | −14,9 s, bước 0,1 s | Cấp điện igniter ở 0, tài liệu ghi dừng thử khoảng 800 s |

Mốc âm là dữ liệu log trước thao tác t=0 của thử nghiệm. Mỗi sheet và vị trí cảm biến có cột thời gian riêng và có thể khác độ trễ máy đo. Căn trên lưới 1 giây theo tọa độ thời gian công bố, chỉ dùng mẫu đã có và còn mới theo cadence kênh. Bảng ghi tuổi mẫu, bỏ trống ngoài dải đo và giữ giá trị CO âm để xem xét lệch chuẩn. Chưa xác nhận bù offset vật lý hoặc mốc bắt đầu smolder từng lượt. Workbook có phần sau kết thúc ở một số kênh. Bốn file căn chỉnh phục vụ kiểm chứng nguồn, chưa dùng cho hiệu năng model hay dự báo.
