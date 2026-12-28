# Nguồn nhãn và xác nhận

Phase 6B giữ AN_TAM_REAL_V2 theo byte. Nhãn mới nằm trong bảng cấp incident của V3, khóa bằng ID giống Phase 6A và checksum cohort. 124 cụm gốc vẫn còn trong hồ sơ cũ. 34 cụm có mẫu trong cửa sổ ±300 giây được đưa vào trang xác nhận cục bộ.

| Phân loại | Tiêu chí |
|---|---|
| USER_CONFIRMED | Chủ dự án xác nhận hiện tượng ở một cụm. I123 giữ nguyên xác nhận thử khí từ Phase 6A. |
| USER_CONFIRMED_WITH_REFERENCE | Chủ dự án ghi thêm tên tài liệu đối chiếu. Trường này chỉ ghi sự hiện diện của tham chiếu người dùng, chưa chứng minh nội dung đã xác minh độc lập. |
| INDEPENDENT_GROUND_TRUTH | Cần dữ liệu bên ngoài ghi nhận hiện tượng và liên kết được theo timestamp. Trang xác nhận không tự gán cấp này. |
| FIRMWARE_RULE_LABEL / EVENT_LOG_LABEL | Nguồn cũ trong dữ liệu cấp frame và log riêng. Các nhãn FIRE/FLAME và SMOKE_WARNING không tự đổi sang hiện tượng thực. |
| UNVERIFIED | Chưa nhận kết quả của chủ dự án. Mặc định nhãn nội dung UNKNOWN. |
| UNKNOWN | Chủ dự án lưu lựa chọn không nhớ hoặc không rõ. Không phải exposure âm. |

Hai nhịp hạ AO nằm chung I123. Gợi ý gần nhau hoặc trùng cửa sổ giúp chỉ ra rủi ro đếm trùng, còn xác nhận hai cụm là cùng một lượt thử phải đến từ người dùng. Nhiều nhãn trong một cụm không làm tăng số lượt độc lập. Một nhãn người dùng chọn “Cháy thực tế được xác nhận” vẫn cần nguồn tham chiếu riêng trước khi lên cấp ground truth độc lập.
