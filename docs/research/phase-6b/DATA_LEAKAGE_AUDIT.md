# Kiểm soát rò rỉ

- 34 cửa sổ tạo **6 nhóm chồng mẫu liên thông** theo timestamp. Đó là block bảo thủ cho chia tập, không phải sáu lượt thử độc lập. Nếu chủ dự án gộp thêm cụm thành cùng phiên, hợp các group tương ứng trước khi chia.
- Không chia theo hàng hay gán các mẫu ở cửa sổ của một incident sang hai tập. Purge tối thiểu bằng cửa sổ đặc trưng dài nhất tại biên thời gian. Không chuẩn hóa dựa trên test.
- I123 luôn là một lượt. Negative chỉ được đưa vào endpoint xác nhận khi có căn cứ exposure, không lấy firmware NORMAL để tự tạo lớp âm.
- G5, EN‑54 Large Scale 3/Small Scale và FR4019 Phase 5 vẫn giữ kết quả cũ. Không dùng chúng để chọn cấu hình mới rồi gọi là test độc lập.
- Nguồn wind-tunnel có các bản raw và downsampled cùng thử nghiệm. Giữ duy nhất một representation mỗi lượt trong một benchmark. Mẫu trước/sau của cùng lượt không được tách qua partitions. Nhãn khí và thời điểm intervention không được làm input. Không chuyển nguồn này thành AN_TAM_REAL.
- UCI 309 khóa 30 cấu hình vào các tập 18/6/6. Hai lần hiệu chỉnh parser và xử lý cửa sổ thiếu dựa trên lỗi ở train, trước khi mở giá trị holdout. Lần chạy cuối ghi hash khóa và ngưỡng validation trước khi đo 36 lượt test. Cửa sổ test thiếu phải trả UNKNOWN theo protocol. [Khóa UCI 309](UCI309_LOCK.json)
