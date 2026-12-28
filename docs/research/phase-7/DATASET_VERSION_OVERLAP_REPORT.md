# Đối chiếu hai phiên bản

Ghép định danh node qua bốn chữ số cuối. Ghép các đoạn thử theo scenario và giao khoảng thời gian của cùng suite. E0–E3 là mã lần lặp theo scenario. Không dùng E0 đơn lẻ như một incident ID. Lấy đoạn thí nghiệm từ các tick liên tiếp có ít nhất một node đánh dấu experiment khác Background.

| Tầng kiểm đếm | Fire | Nuisance | Tổng |
|---|---:|---:|---:|
| Bảng 3 bài báo | 12 | 6 | 18 |
| Đoạn non-background trong CSV gốc | 13 | 7 | 20 |
| Đoạn curated đủ định danh, ghép 1:1 về CSV gốc | 12 | 7 | 19 |
| Chỉ xuất hiện trong CSV gốc | 1 đoạn Cable | 0 | 1 |

Curated có 3 Wood, 3 Candles, 3 Cable, 3 Lunts, 4 Ethanol, 2 Deodorant và 1 Hairspray. Số ethanol cao hơn bảng bài báo đúng một đoạn. CSV gốc có một đoạn Cable riêng dài gần 40 phút không có bản đối chiếu curated. Chưa biết lý do nhà xuất bản loại đoạn này. Đoạn raw-only được giữ trong audit, nằm ngoài benchmark. Các đoạn tách về mặt lịch thử có thể dùng làm đơn vị chia nhóm, vẫn chia sẻ phòng, node và điều kiện campaign. Không có xác nhận độc lập bổ sung cho đoạn Cable raw-only.

19 cặp có cùng mốc bắt đầu ở lưới 10 giây. Mốc kết thúc curated chênh từ −720 đến +170 giây. Khi ghép nearest theo node trong 15 giây, 304.856 hàng curated có phần tử tương ứng, trong đó 219.893 hàng gần nhất với dữ liệu gốc nằm **sau** tick curated. Chỉ 84.539 hàng ghép gần có toàn bộ kênh chung bằng nhau trong dung sai số học. Điều này không xác định thuật toán nội suy của tác giả, nhưng đủ để loại kênh curated khỏi suy luận causal. Benchmark dùng bản gốc cho feature và dùng curated cho annotation/tham chiếu.

19 đoạn Background không gán run trên lưới curated là các khoảng quan sát trong cùng campaign. Không cộng chúng thành 19 thí nghiệm non-fire độc lập. [Bài báo](https://doi.org/10.3390/fire6080323) · [Deposit](https://doi.org/10.17632/npk2zcm85h.2)
