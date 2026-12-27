# An Tâm · Nghiệm thu và bàn giao nghiên cứu

Nguồn firmware do chủ thiết bị báo đã nạp từ `main` tại checkpoint `93e9f9d`. Đợt này chỉ bổ sung công cụ nghiên cứu, adapter host và hồ sơ nghiệm thu. Rule V3, ngưỡng 32/30 °C, cutoff 30 giây, firmware, UI và APK 1.3.0 đã ký giữ nguyên.

## Smart Connectivity và Phase 1B

| Phạm vi | Bằng chứng mới hoặc kế thừa | Trạng thái |
| --- | --- | --- |
| SC-25 | 44 frame thật qua WebSocket trong cửa sổ 90 giây và 55 bản ghi Supabase. Hai nguồn chồng thời gian. | PASS live cho dữ liệu production |
| BLE, OLED, không nút | Hướng dẫn kiểm discovery và xác thực mà không gửi thông tin một mạng mới. | Chờ kết quả Android do chủ thiết bị thao tác |
| Đổi Wi‑Fi, năm hồ sơ, failover, mật khẩu sai, SoftAP và tự đóng | Kế thừa logic host/build đã đạt. Ca làm đổi cấu hình hoặc ngắt mạng cần môi trường thử riêng. | Chưa đo tỉ lệ thành công hoặc thời gian chuyển mạng thật |
| F02, F05, F11 | Host Smart Connectivity chạy qua kiểm tra fence, cutoff ở 30.000 ms, ACK sai thiết bị/sai thứ tự, giữ đầu queue khi erase lỗi, replay và RESET chờ mẫu mới. | PASS host |
| F16 | Production nhận frame có epoch và sequence. Kế thừa kiểm tra watermark sau restart, replay và out-of-order trên staging. | Còn ca reboot bo thật có kiểm soát |
| HW‑01–06 và FCM | Kiểm tra mạng theo dõi thụ động. Ca GPIO/relay, mất nguồn, NVS pressure, output vật lý và FCM cần fixture hoặc Firebase staging phù hợp. | Xem ma trận nghiệm thu |

Phân vùng NVS trong backup trước đây là 20.480 byte. Phép thử host đo record journal 128 byte và kích thước cấu trúc store 4.168 byte. Chưa có free entries, p50/p95/max commit và erase, tuổi thọ ghi hoặc jitter khi ép hàng đợi trên bo. Giữ chính sách hiện hành và để quyết định overflow sau HW‑06.

## Phase 2A

| Nguồn | Kết quả |
| --- | --- |
| AN_TAM_REAL · WebSocket | 44 dòng, median interval 2,022 giây và P95 2,049 giây. P95 độ lệch tuyệt đối mẫu → Worker 0,660 giây, có lượng tử hóa timestamp nguồn. Không có frame trùng, timestamp trùng, timestamp đảo thứ tự hoặc gap vượt 3× median trong cửa sổ. Cả 44 dòng NORMAL, MANUAL và DHT OK. |
| AN_TAM_REAL · Supabase | 55 dòng, median interval 10,039 giây. Cả 55 dòng NORMAL. Bảng không lưu timestamp lấy mẫu, boot ID và sequence cho đường ghi này. |
| Kiểm tra đầu dò | MQ-2 ở 4.095 trên tất cả dòng của hai tập chồng thời gian. Firmware mô tả AO bình thường ở mức cao; cửa sổ đo không phân giải biến thiên khí. WebSocket ghi 29,7–29,8 °C và 53,4–53,7 %RH. P95 chênh liền kề khoảng 0,1 °C và 0,1 điểm %RH. Flame và cờ output tắt trong cửa sổ, chưa có phép đo tín hiệu hoặc kiểm chứng sự kiện cháy độc lập. |
| PUBLIC_REAL | 90 lượt NIST TN 1947 được đối chiếu workbook và hai checksum. Giữ nhãn độc lập ở cấp lượt thí nghiệm. |
| SIMULATED | Chuẩn hóa lại 43 dòng từ ba kịch bản host ở source hiện tại. Các nhãn mô phỏng giữ provenance riêng. |

Dataset sản xuất gắn nhãn `UNLABELED`. Cả hai cửa sổ thuộc cùng một thiết bị và nhóm phân tích. Dữ liệu thô, token, khóa và định danh tại hệ thống vận hành giữ ngoài Git.

## Digital Twin và IoT chịu lỗi

Từ 44 mẫu production, Twin ghép được 42 cửa sổ đầu vào theo thời gian Worker nhận. Hai cửa sổ không có cặp cảm biến trong dung sai. Trong 42 cặp, trạng thái, mode, cờ bơm/quạt/còi, DHT và Flame đều khớp 42/42. Không quan sát chuyển trạng thái trên bo ở cửa sổ này. Phép đo sai số thời điểm chuyển hoặc tiếp điểm vật lý vẫn mở.

Hybrid staging kế thừa có H1, H5, H20 và H100. H100 gồm một bo và 99 nguồn mô phỏng, ghi 297 telemetry mô phỏng, 99 event mô phỏng, P95 SignalR 920,65 ms và ACK mô phỏng 800,72 ms. Không ghi mất event hay trùng trong phép thử đó. ACK vật lý vẫn chưa đo. Đợt mới thu 10 frame thụ động từ một ESP32 trong 20 giây, đồng thời chạy bốn Twin cô lập trong SQLite với 24 telemetry mô phỏng. Hai đường giữ nguyên namespace và nơi lưu riêng.

## Phase 2B · Benchmark ngoài hệ thống

NIST TN 1947 là bộ dữ liệu đo trong phòng thử. Nhãn xác định điều kiện thí nghiệm ở cấp lượt từ tài liệu NIST. G1–G3 dùng train, G4 dùng validation, G5 dùng test. Holdout có 6 lượt cháy và 12 lượt nấu tạo nhiễu. Benchmark dùng cửa sổ 120 giây theo đồng hồ của bộ dữ liệu. Proxy rule dựa trên nhiệt độ và CO. Firmware V3 dùng đầu vào khác.

| Mô hình ngoại tuyến | Precision | Recall | F1 | PR-AUC | Tỷ lệ báo nhầm trên lượt nuisance |
| --- | ---: | ---: | ---: | ---: | ---: |
| Proxy Rule | 0,667 | 0,667 | 0,667 | 0,742 | 2/12 |
| Logistic Regression | 1,000 | 0,167 | 0,286 | 0,438 | 0/12 |
| Random Forest | 0,353 | 1,000 | 0,522 | 0,649 | 11/12 |
| Hybrid proxy | 0,667 | 0,667 | 0,667 | 0,768 | 2/12 |

Hybrid giữ F1 và tỷ lệ báo nhầm bằng proxy rule trên holdout này. Số liệu latency, CPU và bộ nhớ Python nằm trong `NIST_BENCHMARK.json`. Chưa có số đo thời gian cảnh báo sớm hoặc hiệu lực trên An Tâm. Những dữ liệu cần bổ sung gồm mốc onset độc lập, tình huống nhiễu ngoài lab, log sự cố độc lập ở thiết bị đích và holdout theo thiết bị/địa điểm nếu có nhiều thiết bị. AI vẫn là công cụ tư vấn nghiên cứu ngoại tuyến.

Xem [phương pháp, ba hướng nghiên cứu và nguồn dữ liệu](RESEARCH_HANDOVER_METHOD.md), [ma trận nghiệm thu](ACCEPTANCE_HANDOVER_MATRIX.csv) và [ca thao tác Android/bàn thử](MANUAL_ACCEPTANCE_HANDOVER.md).
