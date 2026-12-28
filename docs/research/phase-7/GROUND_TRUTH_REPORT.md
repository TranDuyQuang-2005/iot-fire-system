# Ground truth và mốc thời gian

Nhãn điều kiện lấy từ bố trí thử có kiểm soát do tác giả mô tả. Dùng nhóm vật liệu fire và nhóm nuisance trong cùng nguồn. CSV gốc có scenario_label, anomaly_label và ternary_label. CSV curated thêm experiment_number, progress_label, fire_label, fire_label_control, đồng thời thay nghĩa ternary_label, chỉ còn Background và Fire. Trong curated, nuisance nằm trong nhóm NoFire của nhãn nhị phân. fire_label và fire_label_control bằng nhau ở cả 304.920 dòng, vì vậy không phải hai nguồn xác nhận độc lập.

Giai đoạn ghi nhận gồm Ignition, Outgasing, Smoldering, Glowing, Flaming, Ventilating, End_of_Experiment, Spray và Unknown. 540 tick có các node bất đồng fire label, 100 tick bất đồng progress. 13.543 dòng mang Fire ngay trong Ventilating và 3.943 dòng mang Fire trong End_of_Experiment. Vì vậy lọc pha hoạt động và yêu cầu đa số ít nhất năm node khi xác định mốc active. Không xem việc nối nhãn giữa node là bằng chứng vật lý độc lập.

Mốc vận hành fire là tick đầu có đa số Fire và pha hoạt động. Đối chứng nuisance lấy tick đầu có đa số scenario tương ứng. Bài báo phân biệt giờ bắt đầu thử t₀ với thời gian sản phẩm cháy thực sự xuất hiện, nhưng không cung cấp hồ sơ onset vật lý theo từng lượt liên kết được với CSV. Mốc Flaming trong curated hữu ích để mô tả thứ tự, chưa có đối chiếu video hoặc đồng hồ độc lập xác minh trên từng trial. Không gán onset vật lý từ nhãn Fire, Ignition, threshold UV hoặc mốc gửi dữ liệu.

[Bài báo, mục 3.2–3.3 và 4.3](https://doi.org/10.3390/fire6080323)
