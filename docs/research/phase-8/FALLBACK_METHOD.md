# Causal fallback Phase 8

So với Phase 7, lấy tối đa 120 giây lịch sử và giữ mẫu mới nhất không quá 40 giây, kèm ít nhất ba mẫu gần và bốn mẫu nền riêng. Ngưỡng 40 giây cho phép xem xét lỗi trễ ba chu kỳ 10 giây, chừa thêm một chu kỳ, vẫn từ chối khoảng đứt quá năm chu kỳ. Đây là giới hạn thăm dò của mô hình lab, không thay ngưỡng freshness safety trong firmware.

Khi trễ, mã chặn dữ liệu chưa tới deadline và giữ khoảng cách thời gian thực cho trend. Mã phạt tuổi mẫu và giảm reliability nếu thiếu node. Shape ổn định nhờ mask theo đặc trưng. Ô 0 nội bộ chỉ là placeholder có mask, không phát ra như số đo. Gói trùng key node–tick giữ lần đến đầu. Probe clock skew dùng tick/sequence tham chiếu độc lập trong mô phỏng; chưa khẳng định field schema có chỉ số đảm bảo đồng bộ tương đương.

Full model cần ba nhóm có dữ liệu. Khi thiếu nhóm, nhánh chung dùng hai kênh nhiệt/ẩm hoặc một kênh với biên score tối thiểu 0,12 so với 0,50. Tách UNKNOWN khỏi negative. Ngưỡng score chọn từ ba giá trị cố định trên 4 lượt validation và giữ nguyên ở các phép thăm dò. Mô hình không có tuyên bố calibration xác suất trên hiện trường.
