# Đánh giá mốc cảnh báo trong dataset

Không có onset cháy vật lý độc lập theo từng lượt, nên kết quả là **độ trễ so với mốc annotation**. Mốc fire là tick đầu đã gắn đa số Fire trong pha hoạt động. ALERT được tính ở quyết định thứ hai liên tiếp cách nhau 10 giây, cả hai ở pha active và sau mốc. Báo động trước mốc được thống kê riêng vì chưa biết hiện tượng đã bắt đầu vật lý hay chưa.

| Phương pháp | Độ trễ so với mốc dataset trên bốn lượt fire | Trung vị |
|---|---|---:|
| Rule proxy | 10, 10, 80, 220 giây | 45 giây |
| Random Forest | 10, 10, 10, 10 giây | 10 giây |
| Hybrid V5 | 10, 10, 20, 60 giây | 15 giây |
| Hybrid temporal | 10, 10, 30, 60 giây | 20 giây |

Ở lượt nến duy nhất trong test có mốc Flaming curated, Hybrid temporal xác nhận ALERT 100 giây trước mốc Flaming ghi trong dataset, sau mốc Fire tham chiếu 10 giây. Đây là khoảng cách giữa hai annotation/decision trên lưới mẫu, chưa xác minh là phát hiện trước thời điểm flaming vật lý. Không suy ra dự báo trước onset.

Ở điều kiện sạch, Hybrid temporal không phát ALERT liên tiếp trên cả ba cửa sổ nuisance và các cửa sổ nền ngắn đã xét. Có một lượt có xác nhận ALERT trước mốc tham chiếu của dataset trong phạm vi đánh giá. Với lỗi phối hợp, một nuisance bị gắn cờ trong trace. Mẫu và thời gian quan sát nhỏ, tỉ lệ báo nhầm ngoài hiện trường chưa xác lập.

[Yêu cầu ground truth](GROUND_TRUTH_REPORT.md)
