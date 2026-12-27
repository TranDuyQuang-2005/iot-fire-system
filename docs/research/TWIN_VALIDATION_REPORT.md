# Kết quả Digital Twin

Sáu kịch bản ghép có 92 frame, 22 lần đổi trạng thái và bảy trạng thái xuất hiện trên tổng thể. Có 73/73 frame so trực tiếp cùng C++ trùng khớp trong năm kịch bản không phân đoạn, gồm trạng thái và các trường ngõ ra/timer của adapter. Kịch bản reboot phân đoạn tái lập trên Twin, chưa có điểm so trực tiếp qua một tiến trình host duy nhất. Cả sáu kịch bản tái lập cùng trace chuẩn hóa.

Ma trận có 14 dòng EDGE_OBSERVED, 8 NOT_OBSERVED và 11 HOLD/BOOT không đếm là cạnh đổi trạng thái. Một số hàng dùng chung cặp trạng thái với điều kiện guard khác nhau. Kết quả chỉ nhận diện cạnh từ trace, không phải độ bao phủ 141 rule hay kiểm định từng dòng guard trong 33 điều kiện. Xem [ma trận](TWIN_COVERAGE_MATRIX.csv) và [metrics](TWIN_METRICS.csv).

Host đạt khoảng 15 đến 1398 giây thời gian ảo mỗi giây host trong lần đo. Chạy đầu tiên có overhead khởi động trong phép đo. Tái lập timestamp của fixture là phép đo mô phỏng, sai lệch timing vật lý còn thiếu. Các trạng thái trong khi cháy trên phần cứng, GPIO/cutoff, reset điện và HW-01–06 còn BLOCKED.
