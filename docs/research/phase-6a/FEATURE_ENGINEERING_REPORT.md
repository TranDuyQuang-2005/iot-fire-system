# Đặc trưng causal

| Nhánh | Đặc trưng |
|---|---|
| Nhiệt/ẩm | Nhiệt và RH hiện tại, slope nhiệt theo giây nhận, RH so với mean trước 60 s, mean nhiệt và std RH 60 s |
| AO | ADC raw, mức giảm so median nền 120 s trước mẫu, slope AO, mean/std 60 s và tỷ lệ số mẫu AO≤2000 trong cửa sổ |
| Fusion | Hai nhánh trên, FlameDetected và correlation nhiệt–AO 120 s chỉ khi cả hai chuỗi có phương sai |
| Reliability | Đếm mẫu nền, đủ khí/nhiệt–ẩm, DHT stale/không hợp lệ, AO ngoài dải và missingness. Đầu thang 4095 vẫn được giữ để nhận ra chuyển ra khỏi mức trước đó. |

STD, rolling mean và correlation trống khi thiếu điều kiện. Không điền giá trị vật lý vào khung thiếu. Nếu IF có feature đã được fit và giá trị của feature đó bị thiếu, dùng median **feature** chỉ từ train cho input của model. Kênh mất hoàn toàn bị gate trước inference tương ứng. Feature không biến thiên trong train được bỏ khỏi estimator. Dữ liệu giả lập thiếu/hằng chỉ ở bảng stress và có tên biến thể rõ ràng.

Các slope dùng received time, phản ánh vật lý lẫn nhịp ingest. Không dùng tốc độ biến thiên này để ước lượng thời gian phản ứng vật lý. Điều kiện lấy mẫu thường (~10 s) và chuyển trạng thái (~2 s ở một số đoạn) khác nhau, tỷ lệ mẫu không đồng nhất với tỷ lệ thời gian.
