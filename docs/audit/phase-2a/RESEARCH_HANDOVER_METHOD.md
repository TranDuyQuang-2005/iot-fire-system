# Phương pháp nghiên cứu và tái lập

Checkpoint production dùng để đối chiếu là `93e9f9d`. Các công cụ trong đợt này chỉ chạy ngoài firmware. Thư mục xuất dữ liệu đặt ngoài cây Git hoặc dưới `outputs/` đã ignore.

## Thu và kiểm dữ liệu An Tâm

1. Dùng Node.js 22 và token phiên An Tâm hợp lệ đã được cấp quyền đọc. Nạp token qua biến môi trường `ANTAM_CAPTURE_TOKEN` trong tiến trình cục bộ. Chạy `node tools/phase-2a/observe-live.mjs <private-json> 90`. Công cụ chỉ nghe bản tin WebSocket của một thiết bị.
2. Đặt khóa Supabase đã được cấp quyền trong `ANTAM_SUPABASE_KEY` của tiến trình cục bộ. Chạy `python tools/phase-2a/production.py --since <UTC-ISO> --until <UTC-ISO> --live <private-json> --firmware <observed-provenance> --out <private-dir>`. Bỏ hai giới hạn thời gian nếu chỉ nhập tệp realtime. Bỏ `--live` nếu chỉ lấy lịch sử. Snapshot đã dùng khoảng hai giờ và tối đa 900 dòng; chương trình chỉ dùng HTTP GET.
3. Dùng Python 3.10 và `tools/phase-2a/requirements-benchmark.txt`. Schema đầu ra là [DATA_SCHEMA.json](DATA_SCHEMA.json). Giữ lịch sử DB và realtime thành hai tập phân tích, với cùng nhóm thiết bị. Cửa sổ trùng nhau không tạo hai tập độc lập. Tệp NDJSON dùng bí danh bo và mã boot đã bút danh. Không đưa giá trị xác thực, tệp capture thô hoặc NDJSON production lên GitHub.

Timestamp trong DB là lúc ghi nhận. Khi bảng không giữ timestamp lấy mẫu, sequence hay boot ID thì các trường đó để trống. Realtime giữ UTC lấy mẫu và giờ Worker nhận, cùng độ lệch có lượng tử hóa một giây. Kiểm số dòng thiếu, trùng frame, trùng timestamp, thứ tự và khoảng trống vượt ba lần median. Độ biến thiên báo cáo bằng P95 chênh tuyệt đối hai mẫu liền nhau trong các khoảng không có gap lớn. Đây là đặc trưng biến thiên quan sát, chưa phải phép đo độ nhiễu đã hiệu chuẩn. Cờ output đến từ firmware. Tất cả dòng AN_TAM_REAL trong đợt này để nhãn trống.

## NIST TN 1947

National Institute of Standards and Technology công bố [dữ liệu và bảng đối chiếu thí nghiệm](https://www.nist.gov/el/fire/engineered-fire-safety/data-smoke-alarm-performance), [DOI 10.18434/T4530X](https://doi.org/10.18434/T4530X) và [báo cáo TN 1947](https://doi.org/10.6028/NIST.TN.1947). Giấy phép trong danh mục trỏ tới [điều khoản NIST](https://www.nist.gov/open/license). Bản dẫn xuất ngày 27/12/2026 trích các mẫu 0–120 giây, chuẩn hóa cột và bổ sung manifest chia nhóm. Dữ liệu gốc thuộc NIST, được cung cấp nguyên trạng theo điều khoản và không kèm bảo đảm.

Tải [Room Data](https://www.nist.gov/document/roomdatazip) và [bảng kết quả](https://www.nist.gov/document/summarynistsmokeboxroomresultsxlsx). Chạy `python tools/phase-2a/nist_benchmark.py --room <room.zip> --summary <summary.xlsx> --out <private-dir>`. Công cụ xác minh SHA‑256 đã khóa của hai đầu vào. Mã thí nghiệm đối chiếu theo workbook Room. FFoam và SFoam là điều kiện cháy. BHB, FryHB, SF và Toast là các điều kiện nấu tạo nhiễu. Nhãn độc lập gắn với **toàn lượt thí nghiệm** và nằm trong manifest riêng. Từng dòng cảm biến giữ nhãn trống. Bộ benchmark không sử dụng kênh còi, trạng thái cảnh báo, tên thí nghiệm, công suất bếp, đặc trưng nhận diện nhóm hoặc các mẫu sau cửa sổ 120 giây.

Giữ toàn bộ lượt của nhóm G1–G3 cho train, G4 cho validation và G5 cho test. Kiểm tra SHA‑256 theo lượt để loại trùng chính xác giữa các nhóm. Bốn lượt có thiếu một số mốc giây, giữ dữ liệu thực đo. Mô hình dùng độ thay đổi P90 so với median 0–20 giây và P90–P10 cho nhiệt độ, độ ẩm, CO và CO₂. Imputation và scaling chỉ fit train. Ngưỡng máy học và lựa chọn AI cho hybrid chỉ dùng validation. Proxy rule dùng nhiệt độ và CO, chọn mức tham chiếu P95 từ nuisance ở train. Hybrid OR kết hợp proxy rule và AI. Các chỉ số tính theo lượt, gồm tỷ lệ báo nhầm trên lượt nuisance. Đo inference sau khi đã tạo đặc trưng, trên máy host, với P50/P95, CPU time và peak Python do `tracemalloc` đo. Peak này không bao gồm RSS đầy đủ hoặc bộ nhớ nhúng ESP32.

CO ppm mẫu tham chiếu của NIST khác MQ-2 ADC An Tâm. Bộ dữ liệu này đủ cho benchmark phân loại điều kiện ngoài hệ thống, chưa đủ để so sánh hiệu lực V3 trên thiết bị đích hoặc đánh giá cảnh báo sớm. Chưa có mốc onset độc lập nối với telemetry sản xuất. XGBoost và mô hình chuỗi thời gian chưa chạy ở đợt này. Tập công khai UCI 357/224 và SB112 đã rà ở [hồ sơ giấy phép](DATASET_LICENSES.md) được giữ để tham khảo, không được trộn vào holdout NIST.

## Ba hướng nghiên cứu

| Hướng | Câu hỏi và thiết kế | Baseline và đóng góp kiểm chứng được | Giới hạn |
| --- | --- | --- | --- |
| Digital Twin theo firmware | Có tái hiện được chuyển trạng thái, fence, cutoff và output logic mà không tác động thiết bị không? Dùng mã sau hợp nhất với stub đồng hồ, NVS, GPIO và Wi‑Fi. So khớp quan sát thật ở trạng thái ổn định và chạy kịch bản lỗi trong host. | Baseline là bộ replay gốc. Adapter host chạy được với firmware Smart Connectivity, gắn rõ ranh giới giữa tín hiệu mô phỏng và cờ output từ telemetry. | Stub Wi‑Fi không mô phỏng RF hay provisioning. Không suy ra điện relay, tải thực hoặc sai số chuyển trạng thái vật lý từ cờ logic. |
| Kiến trúc IoT chịu lỗi | Outbox, ACK, watermark và retry hành xử thế nào khi có mất ghi, reboot hoặc replay? So sánh đường host và tải Hybrid staging đã đo. | Baseline là checkpoint Phase 0C/1B. Phép kiểm hồi quy giữ fence/cutoff và ACK idempotent, có số đo theo số thiết bị ở staging. | Chưa có mất nguồn vật lý có kiểm soát, thời gian commit NVS, ACK thật dưới sự cố hoặc SLO production. |
| Hybrid Rule-based + AI | Đánh giá proxy rule, AI và hybrid với nhãn lượt độc lập và holdout theo nhóm. | So sánh Logistic Regression, Random Forest và hybrid theo cùng nhóm test, công bố cả kết quả không cải thiện F1. Nền tảng dữ liệu tách nguồn thật, công khai và mô phỏng. | Một lab và một nhóm test. Chưa đánh giá được chuyển giao sang MQ-2/Flame hoặc báo sớm thực địa. AI chỉ tư vấn ngoại tuyến, quyền quyết định an toàn vẫn thuộc Rule V3. |

## Điều kiện nghiệm thu thật

Chỉ thử khám phá BLE và xác thực mà giữ nguyên Wi‑Fi của bo production. Các ca đổi hồ sơ, failover cưỡng bức, captive portal và mất nguồn cần bo hoặc bàn thử cách ly có broker/DB staging. Dùng APK 1.3.0 hiện có và điện thoại do chủ thiết bị thao tác. Không cần cáp Android. Chỉ chọn phương án F05 overflow sau khi đo HW‑06 và có quyết định về chính sách lưu.
