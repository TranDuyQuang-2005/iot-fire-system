# Các giới hạn còn mở

- Xác minh với tác giả vì sao metadata đếm ba lượt ethanol trong khi cả hai CSV có bốn, và vì sao đoạn Cable thêm của CSV gốc bị loại khỏi curated.
- Xác minh nguồn và đồng bộ các mốc quan sát vật lý. Các timestamp Fire/Flaming của CSV chưa làm căn cứ đo dự báo trước onset.
- Thu thập thêm site và lượt nuisance độc lập trước khi ước lượng deployment risk. Kết quả sạch hiện dùng bốn fire và ba nuisance.
- Cải thiện độ phủ dưới mất gói/trễ. Lỗi kết hợp ở lưới thời gian hiện làm cả bảy decision tại +120 giây trả UNKNOWN và có một nuisance gắn cờ khi xem cửa sổ rộng hơn.
- Hiệu chuẩn dự báo cần nhiều lượt validation. Số liệu Brier cho thấy Platt hiện giảm chất lượng xác suất của Hybrid trên tập test nhỏ.
- Chưa có cohort tương thích về clock/baseline để kiểm định mô hình đa cảm biến qua miền. V4 chưa đủ chuẩn supervised fire trên thiết bị.
