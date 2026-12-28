# AN_TAM_REAL_V2

Dataset nghiên cứu cục bộ cho một thiết bị, gồm 5.675 dòng SensorReadings đã chuẩn hóa và bảng đối chiếu 218 Events, 94 Alerts, 118 Commands được chọn cột. Giữ provenance riêng ADC, DHT, Flame, mode, state, đầu ra, giờ nhận, uptime và cờ gap. Model không dùng Chủ thiết bị, ID nội bộ hay free text. Dữ liệu thô nằm ở thư mục private với ACL tài khoản người dùng Windows, SYSTEM và Administrators. Không commit dữ liệu thô.

- **A, nền môi trường.** Dòng NORMAL và DHT có thể sử dụng theo cờ hiện có. Nền không phải bộ negative exposure xác nhận.
- **B, biến thiên.** Đánh dấu đầu thang/hụt AO, mức thay đổi thô, cờ Flame và feature causal nhiệt/ẩm. Biến thiên đồng thời được biểu diễn qua bảng cửa sổ và correlation với điều kiện có phương sai.
- **C, sự kiện.** Cửa sổ ±30/60/120/300 giây, các đoạn mất lâu chỉ giữ sát hai đầu và ghi tách marker.
- **D, lỗi và khoảng trống.** Gap nhận, uptime giảm, timestamp trùng nếu có, cờ DHT từ firmware, ADC ngoài dải nếu có, cùng log kết nối.
- **E, nguồn nhãn.** V2 phân biệt state cấp frame, event/command tại khoảng thời gian và xác nhận gas cấp incident qua bảng riêng.

Dữ liệu thực mang nhãn `AN_TAM_REAL`; nguồn onset chưa có. Bảng per-day giữ ngày thiếu riêng và không nội suy. Phạm vi danh tính dùng alias `AN-TAM-01` trong dataset. ZIP chứa mẫu chuẩn hóa và chi tiết cửa sổ đã bỏ primary ID; bản REST đầy đủ đã giới hạn cột giữ cục bộ. Không tái phân phối công khai dữ liệu hiện trường. [Manifest](DATASET_MANIFEST.json)
