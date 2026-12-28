# Giới hạn Phase 4

- Large Scale 3 cùng địa điểm với tập phát triển và chỉ có 20 lượt phân tích chính. Bootstrap không hạch toán nhiều địa điểm. Small Scale chưa có cửa sổ tương thích dưới đơn vị đã khóa. Cả hai tập đã mở theo protocol, mọi phát triển tiếp theo cần cohort ngoài khác để tuyên bố kiểm định mới.
- Hệ sensor EN‑54 và FR4019 thiếu mapping có hiệu chuẩn sang AN_TAM_REAL. MQ‑2 AO sản phẩm vẫn bão hòa trong mẫu quan sát. Không suy luận tính chính xác hoặc drift trên thiết bị thật.
- FR4019 chỉ có hai fire condition và hai nuisance trong pilot, onset smolder chưa biết. G5 kế thừa của NIST không dùng để tuning.
- Mô phỏng queue dùng tick, 128 byte/slot giả định và một đường commit/ACK rút gọn. Tracemalloc chỉ đo cấp phát Python, không đo heap/NVS hay tuổi thọ flash. Watermark đánh dấu bản đến muộn ở nhánh live trong mô hình; archive phục vụ phân tích giữ record đã commit.
- HW‑01–06 và timing điện/relay vẫn BLOCKED. Phase 4 thu production bằng GET và WebSocket thụ động.
