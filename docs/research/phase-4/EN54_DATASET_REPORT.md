# Kiểm tra và chuẩn hóa EN‑54

Nguồn Zenodo bản 1, DOI 10.5281/zenodo.5707399, CC BY 4.0. Dùng đúng archive đã lưu, đối chiếu checksum toàn bộ và SHA‑256 từng thành viên với registry Phase 3. Có 98 lượt, 727.138 dòng, 52 fire và 46 nuisance. Mỗi dòng chuẩn hóa giữ run, campaign, nhãn điều kiện, metadata vật liệu/ngày, timestamp nguồn và kênh sensor. Không nối các lượt. [Bản phát hành Zenodo](https://doi.org/10.5281/zenodo.5707399)

| Campaign | Lượt | Dòng nguồn | Cadence theo cách đọc cột đã khóa | Kết quả |
|---|---:|---:|---|---|
| Large Scale 1 | 19 | 339.082 | 1 s | Có 16 bước lùi đồng hồ và 92.676 mốc trùng. Dùng đoạn đơn điệu đầu cho benchmark. |
| Large Scale 2 | 23 | 20.349 | 1 s | Bốn cặp trùng prefix 61 bin. Dùng 19 đại diện trong phát triển. |
| Large Scale 3 | 23 | 15.356 | 1 s | Ba lượt cùng prefix có nhãn mâu thuẫn. Tập phân tích chính 20 lượt, 10 fire và 10 nuisance. |
| Small Scale | 33 | 352.351 | 0,001 s nếu hiểu theo `mSeconds` | Dải chiều dài 7,57–19,75 s theo cách đọc khóa. Không có cửa sổ 120 s. Đơn vị vật lý chưa xác minh. |

README mô tả tám kênh MOX dưới dạng conductance, PID/CO/CO₂ là đáp ứng được ghi đơn vị V và hệ thu danh định 10 Hz. Ghi chú xuất CSV khác với tốc độ thu phần cứng và một số giá trị CO/PID vượt thang V thông thường, nên giữ thang số gốc. Tên kênh trong CSV có MLX/MLC/MLV/MLN và có chỗ lệch tên so với bảng README. Không quy đổi nồng độ hoặc ADC. Bảng sau giải nén có thống kê thiếu, hằng số, dải giá trị, bước nhảy gần kề và thời gian theo kênh. Bộ chọn mẫu chỉ dùng cửa sổ đã đến và đánh dấu gián đoạn; tệp chuẩn hóa giữ các mẫu gốc để truy vết.

Không xác định mốc onset từ đường đo. Phân biệt khởi chạy thu mẫu, bước đưa tác nhân vào, gia nhiệt, phát cháy/smolder và kết thúc theo [sổ mốc](ONSET_VALIDATION_REPORT.md).
