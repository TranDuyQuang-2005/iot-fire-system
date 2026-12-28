# Xác minh đồng hồ EN‑54 Small Scale

Bản phát hành Zenodo 1 liên kết DOI phiên bản 10.5281/zenodo.5707399 với DOI tổng 10.5281/zenodo.5643074. Gói ZIP 13.919.803 byte khớp checksum công bố và bản Phase 4. Hai README trong ZIP mô tả thiết bị Arduino DUE thu 10 mẫu/giây. Mục mô tả bảng xuất nói các dòng được ghi mỗi giây. Luận án mô tả cắt tín hiệu prototype 1 thành đoạn một giây trong tiền xử lý mô hình, nhưng không nối thao tác đó với cột `mSeconds` của bản phát hành. [Zenodo](https://doi.org/10.5281/zenodo.5707399) · [Bài báo](https://doi.org/10.1016/j.snb.2021.130961) · [Luận án, §§4.2.1, 5.1 và 6.1.1](https://diposit.ub.edu/server/api/core/bitstreams/ec068527-b932-43a4-96f0-bc90ba9cbe81/content)

Trong 33 CSV Small Scale, cột bắt đầu từ 1, tăng từng số nguyên, không có bước lùi hay timestamp trùng trong mỗi file. Khoảng từ mẫu đầu đến cuối là 7.569–19.749 đơn vị thô. Phase 4 ghi Large Scale dùng cột `Seconds`; 16 lần lùi và 92.676 timestamp trùng thuộc Large Scale 1, không gán chúng sang Small Scale.

| Cách đọc | Cadence | Khoảng thời lượng | Đánh giá |
|---|---:|---:|---|
| Đọc literal mili giây như Phase 4 | 0,001 s | 7,569–19,749 s | Xung đột với quy trình lấy nền khoảng 120 s và thử kéo dài nhiều phút |
| Counter theo tốc độ thu 10 Hz | 0,1 s | 756,9–1.974,9 s | Phù hợp bậc độ lớn theo luận án, chưa có log hay định nghĩa export xác nhận |
| Mỗi dòng một giây | 1 s | 7.569–19.749 s | Thời lượng dài hơn nhiều so với một lượt trong mô tả |

Luận án nói riêng về Small Scale có hai phút nền và nhiều loại chạy khoảng 10–15 phút sau giai đoạn thao tác. Bằng chứng này bác bỏ việc coi 7,6–19,7 giây là thời lượng vật lý toàn lượt theo quy trình mô tả. Cách đọc counter 10 Hz là giả thuyết mạnh nhất. Chưa truy vết được logger/export gốc hoặc hai mốc đồng bộ theo file để xác nhận quy đổi và thời điểm kết thúc. Giữ `BLOCKED` cho chuyển đổi chính thức. Bảng `EN54_CLOCK_HYPOTHESES.csv` trong gói chỉ ghi kết quả đối chiếu đơn vị.
