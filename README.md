# AN TÂM — Hệ thống IoT giám sát, cảnh báo và hỗ trợ xử lý nguy cơ cháy kết hợp Digital Twin, kiến trúc chịu lỗi và Hybrid AI

*AN TÂM — An IoT Prototype for Fire Risk Monitoring, Alerting, and Response Support with a Firmware-Based Digital Twin, Fault-Tolerant Data Delivery, and Hybrid AI*

[Web An Tâm](https://iot-fire-monitoring-85448.web.app/) · [Android v1.3.2 và SHA-256](https://github.com/TranDuyQuang-2005/iot-fire-system/releases/tag/v1.3.2) · [Hướng dẫn Wi-Fi](docs/smart-connectivity-release/USER_WIFI_SETUP_GUIDE.md) · [Ma trận bằng chứng](docs/research/phase-11/SCIENTIFIC_EVIDENCE_MATRIX.csv)

## Tóm tắt

Hệ thống cảnh báo nguy cơ cháy dựa trên ngưỡng có thể phản ứng với tác nhân gây nhiễu, trong khi dữ liệu cảm biến bị thiếu, bão hòa hoặc đến trễ làm giảm giá trị của phân tích từ xa. Gián đoạn mạng còn đặt ra hai vấn đề riêng: sự kiện có được lưu sau khi kết nối phục hồi và dữ liệu lưu lại có còn đủ mới để hỗ trợ quyết định. An Tâm nghiên cứu hai vấn đề này đồng thời với việc kiểm chứng logic điều khiển trên ESP32.

Nguyên mẫu lấy mẫu nhiệt độ, độ ẩm, khí/khói và ngọn lửa. Rule Engine V3 xử lý tại biên; chuỗi EMQX, Cloudflare Worker và Supabase phục vụ giám sát trên Web và Android. Ba hướng nghiên cứu dùng chung một ranh giới điều khiển. Digital Twin chạy lại logic C++ của firmware với ngoại vi và đồng hồ ảo. Kiến trúc chịu lỗi theo dõi giao nhận sự kiện theo ID, ACK sau commit và độ tươi dữ liệu. Hybrid AI kết hợp luật với mô hình học máy, kiểm tra chất lượng đầu vào và trả UNKNOWN khi thiếu căn cứ.

Trong các phép thử riêng, Twin khớp 73/73 frame host; outbox tăng commit duy nhất từ 27/33 lên 33/33 trong một kịch bản mất MQTT mô phỏng. COMMON_SENSOR đạt F1 0,889 trên bảy lượt Mendeley đã mở và trả UNKNOWN cả bảy lượt khi mất dữ liệu kéo dài. Các kết quả hỗ trợ nguyên mẫu giám sát và phương pháp kiểm chứng có thể tái lập. Độ trễ phần cứng, khả năng tổng quát hóa và hiệu quả cháy thực địa còn cần kiểm định. [Báo cáo tiếng Việt](docs/research/phase-10/RESEARCH_REPORT_VI.md) · [Cập nhật Phase 11](docs/research/phase-11/MANUSCRIPT_UPDATE_VI.md)

### Abstract

Threshold-based fire monitoring can react to nuisance exposure, while missing, saturated, and delayed sensor measurements limit remote inference. A network outage also raises two distinct questions: whether an event reaches persistent storage and whether the recovered data arrive in time to inform a decision. An Tâm investigates these questions alongside validation of the ESP32 control logic. The prototype runs a local rule engine and exposes monitoring through a web dashboard and an Android app. A firmware-based Digital Twin replays the production C++ control logic with host adapters and a virtual clock. A durable event outbox uses application acknowledgements after database commit and the evaluation tracks whether recovered data meet live freshness deadlines. An offline hybrid rule and machine learning pipeline applies input-quality gates and can abstain. The host replay matched 73 of 73 aligned frames. In one simulated MQTT outage, unique commits rose from 27 of 33 to 33 of 33. On seven previously opened Mendeley trials, COMMON_SENSOR achieved an F1 score of 0.889 and returned UNKNOWN for all seven under prolonged loss. These results support the prototype and the integrated evaluation method. Independent field validation, physical actuator timing, and transfer across sites remain open. [English manuscript](docs/research/phase-10/RESEARCH_PAPER_EN.md) · [Phase 11 supplement](docs/research/phase-11/MANUSCRIPT_UPDATE_EN.md)

**Từ khóa** · IoT an toàn cháy, firmware-based Digital Twin, durable event delivery, data freshness, selective prediction, Hybrid AI, Edge IoT.

## Mục lục

- [Điểm mới và đóng góp](#điểm-mới-và-đóng-góp)
- [Bài toán và phạm vi](#bài-toán-và-phạm-vi)
- [Ba hướng nghiên cứu](#ba-hướng-nghiên-cứu)
- [Kiến trúc và công nghệ](#kiến-trúc-và-công-nghệ)
- [Phần cứng và Rule Engine V3](#phần-cứng-và-rule-engine-v3)
- [Dataset và phương pháp](#dataset-và-phương-pháp)
- [Đối chiếu công trình liên quan](#đối-chiếu-công-trình-liên-quan)
- [Sản phẩm và nghiệm thu](#sản-phẩm-và-nghiệm-thu)
- [Cài đặt và tái lập](#cài-đặt-và-tái-lập)
- [Giới hạn và điều kiện kiểm chứng](#giới-hạn-và-điều-kiện-kiểm-chứng)
- [Tài liệu tham khảo](#tài-liệu-tham-khảo)

## Điểm mới và đóng góp

| Hướng nghiên cứu | Research gap | Phương pháp đề xuất | Điểm mới trong phạm vi đối chiếu | Đóng góp khoa học | Kết quả thực nghiệm chính | Bằng chứng | Giới hạn |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Firmware-based Digital Twin | Triển khai một mô hình song song dễ làm lệch logic và timer so với firmware | Biên dịch logic C++ hiện hành với adapter ngoại vi, kiểm tra trace qua đồng hồ ảo | Cùng một nguồn logic phục vụ so khớp state, actuator và thời gian logic | Phân tách phép thử parity, transition/guard, replay lịch sử và cách ly advisory | 73/73 frame khớp; cutoff 30.000 ms trên clock ảo | [Báo cáo Twin](docs/research/phase-11/DIGITAL_TWIN_VALIDATION_SUMMARY.md) | Thiếu timing vật lý chuyển trạng thái |
| IoT chịu lỗi và Smart Connectivity | Commit sau phục hồi chưa cho biết dữ liệu đã tới đúng hạn và còn dùng được cho AI | Outbox NVS, app ACK, dedup, watermark và replay có deadline | Đo riêng độ bền lưu trữ, độ tươi và tác động đến quyết định dưới cùng lỗi truyền | Đối chứng send-once/FIFO và so sánh chính sách hàng đợi hữu hạn | 27/33 → 33/33 unique commit trong một fixture mất MQTT; ở Mendeley outage, 295 → 316 commit đến hạn nhưng 0 frame live đủ điều kiện | [Báo cáo chịu lỗi](docs/research/phase-11/FAULT_TOLERANCE_VALIDATION_SUMMARY.md) | Số tick của mô phỏng không biểu diễn độ trễ mạng thực |
| Hybrid AI ngoại tuyến | Cùng một điểm phân loại có thể che mất abstention và sự phụ thuộc kênh cảm biến | Rule + ML, feature chỉ dùng dữ liệu đã đến, kiểm chất lượng và freshness trước khi quyết định | Đo hiệu năng và coverage song song, giữ UNKNOWN và giữ quyền actuator ở firmware | So sánh theo cohort, endpoint và ablation, công bố cả mất coverage và lỗi phân loại | F1 0,889 trên bảy lượt Mendeley đã mở; UNKNOWN 7/7 khi mất dữ liệu kéo dài | [Báo cáo Hybrid](docs/research/phase-11/HYBRID_AI_INDEPENDENT_VALIDATION.md) | Thiếu holdout độc lập mới và kiểm định cháy thực địa |

- **Kỹ thuật.** Logic tại biên, giao nhận sự kiện bền, provisioning ngoại tuyến và giao diện giám sát cùng hoạt động trong một nguyên mẫu.
- **Phương pháp.** Tách độ đúng firmware, độ bền giao nhận, freshness và chất lượng quyết định; giữ nguyên ranh giới an toàn trong từng phép thử.
- **Thực nghiệm.** Đối chứng theo fixture và cohort, ghi mẫu số, endpoint, kết quả âm và giới hạn suy rộng.
- **Ứng dụng.** Web và Android đọc dữ liệu thực; ESP32 giữ xử lý cục bộ khi mất Internet. Khả năng công bố rộng hơn cần bằng chứng vật lý, kiểm định độc lập và đánh giá an toàn tương ứng. [Đóng góp và phạm vi](docs/research/phase-11/SCIENTIFIC_NOVELTY_FINAL.md)

## Bài toán và phạm vi

Ngưỡng riêng lẻ có thể nhầm đáp ứng nuisance với cháy hoặc bỏ sót khi cảm biến suy giảm. Các thử nghiệm báo khói của NIST minh họa nhu cầu có cả ca cháy lẫn nuisance có nhãn nguồn. Ở mức IoT, môi trường nhúng khó quan sát trực tiếp timer, trạng thái và ngoại vi khi lỗi xảy ra. MQTT delivery, commit ứng dụng và freshness là các mốc khác nhau. Burst loss, clock lệch và bão hòa cảm biến có thể làm sai giả định về dữ liệu dùng cho AI. Phạm vi khoảng trống được xác lập qua đối chiếu P2IM, MQTT, nghiên cứu cảm biến cháy, missing data và selective prediction. [Đối chiếu Phase 11](docs/research/phase-11/RELATED_WORK_COMPARISON.md)

Mục tiêu là đánh giá một nguyên mẫu một bo ESP32 và ba lớp bằng chứng. **RQ1:** logic dùng lại trong Twin có khớp log điều khiển và kiểm được guard/timer nào? **RQ2:** hàng đợi bền thay đổi tỷ lệ ghi nhận, độ trễ và lượng dữ liệu đúng hạn ra sao khi mạng lỗi? **RQ3:** gating và lựa chọn kênh ảnh hưởng thế nào đến F1, coverage và UNKNOWN trước nuisance và dữ liệu thiếu? Phép thử gồm host, mô phỏng, replay cohort phòng thử, đối chiếu một bo thật và quan sát production. Trạng thái nguyên mẫu chưa có chứng nhận PCCC thương mại. [Giới hạn nghiên cứu](docs/research/phase-11/RESEARCH_LIMITATIONS_FINAL.md)

| Nhãn | Cách đọc trong README |
| --- | --- |
| REAL | Dữ liệu, thiết bị hoặc môi trường thật trong phạm vi phép thử ghi rõ |
| HOST | Logic chạy trên máy tính với ngoại vi/đồng hồ được thay thế |
| SIMULATED | Workload hoặc lỗi được tạo theo kịch bản |
| OWNER_CONFIRMED | Chủ dự án xác nhận hành vi; chưa thay cho số đo độc lập |
| INFERRED · UNVERIFIED | Suy luận từ dấu hiệu gián tiếp · chưa đủ bằng chứng |
| BLOCKED · OBSERVATION_PENDING | Thiếu điều kiện thử · cửa sổ quan sát chưa đủ |

## Ba hướng nghiên cứu

### 1. Firmware-based Digital Twin

**Phương pháp.** Harness C++17 dùng lại entry point và logic điều khiển, thay đồng hồ, DHT, ADC, GPIO, MQTT và Preferences/NVS bằng adapter host. Virtual ESP32 cung cấp input theo tick, ghi state, mode, timer, cờ chất lượng và đầu ra ảo. Replay lịch sử phân biệt thời gian nhận, prehistory và cửa sổ ghép. Fixture thay đổi cảm biến và đường truyền để kiểm cạnh chuyển, điều kiện giữ, timer và hành vi khi advisory thay đổi. Baseline đối chiếu là trace firmware/ESP32 đã ghép hoặc chính trace host khi đổi duy nhất input advisory. Cách tiếp cận dùng nguồn firmware khác với mô hình ngoại vi cho binary trong P2IM [1]. [Thiết kế harness](tools/firmware-replay/README.md) · [Hướng dẫn Virtual ESP32](docs/audit/phase-1a/DIGITAL_TWIN_USER_GUIDE.md)

| Phép thử và đối chứng | Kết quả | Phạm vi |
| --- | --- | --- |
| Phase 3, so trực tiếp các trace host căn chỉnh | 73/73 frame trong 5 fixture không phân đoạn. Toàn bộ nhóm có 6 fixture, 92 frame | HOST. Mẫu số 73 chỉ dùng cho so trực tiếp |
| Phase 5, timer bơm và RESET | Cutoff 30.000 ms trên đồng hồ ảo, RESET với dữ liệu DHT cũ hoặc thiếu xác minh bị chặn trong fixture | HOST. Tiếp điểm relay và timing thực còn mở |
| Phase 4, giữ output khi thay advisory | 243/243 so sánh state, quạt, bơm và còi trên 81 frame | HOST. Tách khỏi bài thử Phase 8 |
| Phase 8, kiểm lại cách ly | 150 tổ hợp từ 50 frame cutoff/RESET và ba đầu vào advisory | HOST. Có fixture DHT stale riêng |
| ESP32 và MQTT thực, đối chiếu input/output | 15/15 frame khớp cờ gần ổn định; tập riêng ghép được 42/44 cửa sổ | REAL + HOST. Không quan sát chuyển trạng thái vật lý |
| Virtual ESP32 đa thiết bị | Kịch bản 1, 5, 20 và 100 thiết bị ảo | SIMULATED. Quy mô production còn chưa xác minh |

Phase 3 ghi 14 cạnh và 11 hold/boot; Phase 4 bổ sung tám dòng chuyển ở cấp harness. Tổng hợp 33 điều kiện thuộc ma trận chuyển trạng thái, khác với số 141 rule trong audit. Replay lịch sử có trường hợp lệch do clock nhận và phần lịch sử trước cửa sổ; phép ghép gần ổn định chưa giải quyết được các sai khác đó. [Tổng hợp và coverage](docs/research/phase-11/DIGITAL_TWIN_VALIDATION_SUMMARY.md) · [Ma trận coverage](docs/research/phase-9/TWIN_COVERAGE_FINAL.csv) · [Parity thật](docs/audit/hardware-acceptance/DIGITAL_TWIN_PHYSICAL_PARITY_REPORT.md) · [Ghép cửa sổ](docs/audit/phase-2a/ACCEPTANCE_HANDOVER_MATRIX.csv) · [Phân lập Phase 8](docs/research/phase-8/DIGITAL_TWIN_VALIDATION.md)

### 2. IoT chịu lỗi và Smart Connectivity

**Phương pháp.** Durable Event Outbox lưu sự kiện trong NVS với logical event ID. ESP32 retry khi kết nối phục hồi, giữ bản ghi đến khi nhận app ACK tương ứng. Worker ghi sự kiện idempotent rồi phát ACK ứng dụng; ACK của MQTT thuộc lớp giao nhận giao thức [2]. Durable Object kiểm boot/sequence ở đường realtime để hạn chế frame cũ hoặc trùng. Telemetry thường publish mục tiêu 2 giây và được lưu có điều kiện khoảng 10 giây, với nhánh riêng cho trạng thái nghiêm trọng/chuyển trạng thái. Backfill giữ giá trị lịch sử; pipeline advisory chỉ dùng mẫu đáp ứng deadline và freshness. [Giao nhận và giới hạn](docs/research/phase-11/FAULT_TOLERANCE_VALIDATION_SUMMARY.md) · [Thiết kế Worker](cloudflare/worker/src)

| Workload ghép | Baseline | Phương án thử | Kết quả và cách đọc |
| --- | --- | --- | --- |
| Mất MQTT, 33 sự kiện Phase 3 | Send-once | Durable idempotent | Unique commit 27/33 → 33/33, thêm 6 sự kiện; P95 1 → 23,4 tick trên phần được giao |
| Kịch bản ACK, Phase 3 | Send-once; retry thiếu dedup cho đối chứng trùng | Durable idempotent | ACK 21/33 → 33/33 ở ca mất ACK; 15 → 0 ghi trùng ở đối chứng retry/dedup. Cùng kịch bản mất ACK, nhưng dùng đường đối chứng riêng cho số ghi trùng |
| EN54, lỗi phối hợp Phase 4 | Send-once | Durable FIFO | 1.620/2.420 → 2.000/2.420 đến hạn; F1 V5 0,522 → 0,750 trong cùng replay |
| FR4019, mất RH và outage 31 s Phase 5 | Send-once | FIFO | 672/968 → 816/968 đến hạn; F1 bằng 0 ở cả hai nhánh |
| Mendeley, outage 60 s Phase 8 | Send-once | FIFO | 295 → 316 commit đến hạn; hai nhánh đều 0 frame live đủ điều kiện và UNKNOWN 7/7 |
| Hàng đợi 32 slot, workload 100 sự kiện Phase 5 | FIFO | Static/adaptive reserve | Commit 51/45/45. Static giảm mất critical 4 → 0 và tăng tổng mất 49 → 55 |

Các phép so ở bảng là **SIMULATED**, kể cả replay tín hiệu từ dataset thật. Kết quả ủng hộ đánh giá độ bền cùng độ tươi, đồng thời cho thấy chi phí retry và giới hạn FIFO. Production tiếp tục dùng FIFO. Bằng chứng NVS qua boot ở host chưa thay cho thử mất nguồn bo thật. [Benchmark gốc](docs/research/phase-10/FAULT_TOLERANCE_FINAL_EVALUATION.md) · [Số liệu Phase 3](docs/research/FAULT_TOLERANCE_METRICS.csv) · [Transport–AI Phase 8](docs/research/phase-8/FAULT_TOLERANCE_AI_IMPACT.md)

**Kết nối thực tế.** ESP32 thử hồ sơ theo ưu tiên, dùng recency khi ngang ưu tiên, hỗ trợ BLE có xác thực OLED và SoftAP/Captive Portal. Wi-Fi Scan đạt 3/3 khi điện thoại online và 3/3 khi điện thoại offline. BLE offline lưu mạng và có đối chiếu MQTT/telemetry. SoftAP lưu thành công ở lượt thứ hai; lượt đầu timeout 39 trước association/IP. Chủ dự án xác nhận tự chuyển mạng và MQTT phục hồi. Độ trễ association, DHCP, MQTT và jitter chuyển mạng chưa đo; tự kích hoạt SoftAP khi mọi AP đã lưu mất sóng còn BLOCKED. [Nghiệm thu mạng](docs/research/phase-11/NETWORK_RECOVERY_FINAL_REPORT.md) · [Chính sách auto SoftAP](docs/research/phase-11/SOFTAP_AUTO_ACTIVATION_REPORT.md)



### 3. Hybrid AI dựa trên luật và học máy

**Phương pháp.** Đối chiếu rule-only, AI-only và Hybrid theo từng nhiệm vụ. Hồ sơ có Logistic Regression, Random Forest (RF), Isolation Forest và các biến thể V4/V5. Feature dùng nền trước lượt và cửa sổ causal, với mức tín hiệu, xu hướng, độ biến thiên và mask kênh. Gating kiểm tra tín hiệu hợp lệ, kênh sẵn có và độ tươi trước khi dùng mô hình hoặc fallback, rồi trả UNKNOWN nếu thiếu căn cứ. FULL_SENSOR dùng tổ hợp kênh phong phú của phòng thử; COMMON_SENSOR tập trung nhiệt/ẩm trong so sánh tương thích; AN_TAM_NATIVE khảo sát MQ-2 ADC, DHT và cờ Flame của thiết bị. Điều kiện chất lượng và mốc đánh giá được giữ trong model lock và bài replay. [Kiến trúc Hybrid](docs/research/phase-8/HYBRID_AI_ARCHITECTURE.md) · [Model lock](docs/research/phase-8/MODEL_LOCK.json)

| Cohort hoặc phép thử | Baseline / đối chứng | Hybrid hoặc chẩn đoán | Giới hạn |
| --- | --- | --- | --- |
| Mendeley Phase 7, +120 s, 7 lượt giữ riêng ở một site (REAL, đánh giá ngoại tuyến) | Bỏ PM: phát hiện 2/4 fire | FULL_SENSOR: 4/4 fire, 0/3 nuisance báo fire | Ablation trong protocol Phase 7. Chưa có mốc phát cháy vật lý độc lập |
| Mendeley Phase 8, sạch, 7 lượt đã mở (REAL, thăm dò ngoại tuyến) | Phase 7 thermal F1 0,667 | COMMON_SENSOR F1 0,889; TP/FP/FN/TN = 4/1/0/2; precision 0,800, recall 1,000, FPR 1/3, FNR 0/4 và coverage 7/7 | Thăm dò trên cohort tái sử dụng. PR-AUC 1,000 trong bảng score, một FP tại ngưỡng 0,5 |
| Mendeley Phase 8, trễ và đảo thứ tự | Phase 7 thermal coverage 0/7 | COMMON_SENSOR quyết định 7/7; đúng 4/4 fire, báo fire ở 1/3 nuisance | SIMULATED trên dữ liệu thật, giữ nguyên nhãn nguồn |
| Mendeley Phase 8, mất dữ liệu kéo dài | Phase 7 thermal coverage 0/7 | UNKNOWN 7/7, gồm 4 fire và 3 nuisance; coverage 0/7 | Abstention tách riêng với dự báo âm. Không có PR-AUC có nghĩa khi không đủ score |
| FR4019, 8 lượt ngoài Phase 5 ở endpoint 120 s | RF và V5-style F1 0,667 | Hybrid sạch F1 0,500. Lỗi phối hợp có 8/8 quyết định nhưng 0/4 fire được phát hiện | So sánh theo endpoint và cohort, chưa suy ra cảnh báo sớm |
| UCI 309, 36 lượt giữ riêng | RF F1 0,892 | Hybrid F1 0,866 ở pha xả khí. Coverage 100% ở ca bỏ ba kênh được báo | Phân loại theo pha khí, kênh MOX native |
| UCI 270, 4.364 phép đo từ ba batch giữ riêng | Hybrid đủ kênh macro-F1 0,407 | Thiếu bốn kênh, macro-F1 0,290 và coverage 84,8% | Nhận dạng khí theo batch thời gian, ngoài nhiệm vụ cháy |
| AN_TAM_REAL_V4 và AN_TAM_NATIVE | Bỏ AO hoặc mô phỏng AO ghim cao | ADC 4.095 ở 5.672/5.675 frame. Đồng thuận 3/3 frame WARNING trong một lượt gas; khi bỏ AO hoặc ghim rail, còn 0/3 | REAL cho snapshot và fixture cho ablation. Nhãn gas cấp lượt do chủ xác nhận; WARNING là nhãn logic |

[Benchmark COMMON_SENSOR](docs/research/phase-8/COMMON_SENSOR_BENCHMARK.csv) · [Benchmark Phase 7](docs/research/phase-7/MODEL_BENCHMARK.csv) · [FR4019 Phase 5](docs/research/phase-5/CROSS_DOMAIN_BENCHMARK.csv) · [UCI 309](docs/research/phase-6b/MODEL_BENCHMARK_UPDATE.csv) · [UCI 270](docs/research/phase-6c/MODEL_BENCHMARK_UPDATE.csv) · [AN_TAM_NATIVE](docs/research/phase-8/AN_TAM_NATIVE_MODEL_REPORT.md)

Khoảng tin cậy chính xác 95% cho recall ở ca COMMON_SENSOR sạch là 0,398–1,000, cho thấy mẫu 4 lượt dương còn nhỏ. FR4019 đánh giá tại endpoint 120 s theo đồng hồ protocol; phương pháp chưa có mốc để báo độ trễ phát hiện cháy vật lý. So sánh F1 chỉ có ý nghĩa trong cùng nhiệm vụ và endpoint. Bộ đối chiếu Phase 11 chưa xác minh cohort độc lập mới đáp ứng đồng thời nhãn fire/nuisance, run, mapping và license. AI ở phạm vi nghiên cứu ngoại tuyến; trạng thái SHADOW_READY chưa đạt. [Đánh giá độc lập](docs/research/phase-11/HYBRID_AI_INDEPENDENT_VALIDATION.md) · [Cổng triển khai](docs/research/phase-8/DEPLOYMENT_READINESS_ASSESSMENT.md)

### Đóng góp tích hợp

Một quyết định có thể thất bại ở logic nguồn, trong đường giao nhận hoặc tại điều kiện sử dụng dữ liệu. Twin kiểm tra state và actuator ở cùng logic nguồn. Replay đường truyền thay đổi policy giao nhận trên cùng workload và đo riêng commit, deadline và freshness. Hybrid công bố cả dự báo và UNKNOWN trên đầu vào còn hợp lệ. Kiểm thử thay advisory mà giữ nguyên state và actuator nối phần đánh giá nghiên cứu với ranh giới Rule V3. Kịch bản Mendeley có thêm 21 commit đến hạn và vẫn có 0 frame live đủ điều kiện minh họa vì sao ba lớp cần được đánh giá cùng nhau. [Thiết kế tích hợp](docs/research/phase-8/INTEGRATED_RESEARCH_ARCHITECTURE.md) · [Kết quả đối chứng](docs/research/phase-8/FAULT_TOLERANCE_AI_IMPACT.md)

![Sơ đồ tích hợp Digital Twin, giao nhận, freshness và Hybrid AI](docs/assets/readme/research-integration.png)

<details>
<summary>Mã nguồn Mermaid</summary>

```text
flowchart TD
    Rule["ESP32 · Rule V3"] --> Loads["Điều khiển tại biên"]
    Rule --> Source["Telemetry và sự kiện"]
    Rule -. "Logic C++ dùng chung" .-> Twin["Digital Twin<br/>State, actuator và clock ảo"]
    Source --> Delivery["Giao nhận, commit và ACK"]
    Delivery --> History["Lịch sử và realtime"]
    Delivery -. "Replay có deadline" .-> Fresh["Freshness và chất lượng"]
    Fresh --> Hybrid["Hybrid AI ngoại tuyến<br/>Advisory hoặc UNKNOWN"]
    Twin --> Evidence["Ma trận bằng chứng"]
    Hybrid --> Evidence
```

</details>

## Kiến trúc và công nghệ

![Sơ đồ kiến trúc ESP32, production, development và nghiên cứu ngoại tuyến](docs/assets/readme/system-architecture.png)

<details>
<summary>Mã nguồn Mermaid</summary>

```text
flowchart TD
    Sensors["DHT22 · MQ-2 · Flame"] --> Board["ESP32 · Rule Engine V3"]
    Board --> Hardware["OLED · Relay bơm và quạt · Còi · LED"]
    Board <--> NVS["NVS · Outbox và hồ sơ Wi-Fi"]
    subgraph Production["Production"]
        Broker["EMQX Broker"] <-->|Webhook / publish API| Worker["Cloudflare Worker"]
        Worker <--> DB["Supabase PostgreSQL"]
        Worker <--> DO["Durable Object<br/>Realtime và watermark"]
        Worker --> FCM["Firebase Cloud Messaging"]
        Hosting["Firebase Hosting"]
    end
    Board <-->|MQTT/TLS| Broker
    Client["Web Angular · Android / Capacitor"]
    Hosting -->|Web| Client
    Worker -->|REST| Client
    DO -->|WebSocket| Client
    FCM -->|Android| Client
    subgraph Dev["Development / staging"]
        DevStack["ASP.NET Core / SignalR<br/>SQL Server hoặc PostgreSQL · Mosquitto"]
    end
    subgraph Lab["Nghiên cứu ngoại tuyến"]
        Research["Digital Twin · Replay · Hybrid AI"]
    end
    DB -. "Trích xuất được phép" .-> Research
```

</details>

Android thực hiện provisioning qua BLE hoặc SoftAP trực tiếp với ESP32. Firmware dùng nhóm topic `iot/fire/device/<device-id>/` cho `telemetry`, `event`, `command`, `command-response` và `event-ack`. Production dùng WebSocket xác thực tại `/realtime`, REST và webhook EMQX; gói Android dùng cấu hình Worker production đã xác minh. SignalR `/iotHub` thuộc hướng ASP.NET Core và cấu hình frontend development. Đường lệnh production qua API phân quyền và EMQX, sau đó firmware kiểm tra mode, trạng thái và guard. [Nghiệm thu end-to-end](docs/research/phase-10/PRODUCTION_END_TO_END_REPORT.md) · [Cấu hình frontend](frontend/src/environments/environment.ts) · [Hợp đồng Worker](cloudflare/worker/src/index.ts) · [Compose development](docker-compose.yml)

| Nhóm | Công nghệ hoặc phiên bản | Vai trò và môi trường | Bằng chứng |
| --- | --- | --- | --- |
| Firmware | C/C++, ESP32 `esp32dev`, Arduino, PlatformIO espressif32 6.12.0; PubSubClient 2.8.0, ArduinoJson 7.4.3, NimBLE-Arduino 2.5.2 | Logic, MQTT, lưu trữ và BLE tại biên | [PlatformIO](firmware/platformio.ini) · [Arduino IDE](arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino) |
| Giao diện | Angular 20.3.35, Chart.js 4.4.7, Capacitor 8.6.2, Android WebView; SDK min 24/target 36 | Web và Android production | [Package](frontend/package.json) · [Android SDK](frontend/android/variables.gradle) |
| Giao nhận | EMQX Cloud, MQTT/TLS; Cloudflare Workers và Durable Objects; REST/WebSocket | Production ingest, control, broadcast và watermark | [Wrangler](cloudflare/worker/wrangler.jsonc) · [End-to-end](docs/research/phase-10/PRODUCTION_END_TO_END_REPORT.md) |
| Lưu trữ, hosting, thông báo | Supabase PostgreSQL; Firebase Hosting và FCM HTTP v1 | Production lịch sử, phát hành Web, push Android | [Worker](cloudflare/worker/src) · [Firebase Hosting](firebase.json) · [I07](docs/research/phase-10/FCM_OWNER_ACCEPTANCE.md) |
| Backend thay thế | ASP.NET Core/.NET 9, EF Core 9, MQTTnet 4, SignalR; SQL Server trong Compose, có provider Npgsql | Development, staging và phương án triển khai GCP lịch sử; Mosquitto chạy development | [Backend](backend/IotFire.Api.csproj) · [Compose](docker-compose.yml) · [GCP audit](AUDIT_GCP_REALTIME_2026-12-09.md) |
| Nghiên cứu | C++17 host, Python 3.10, scikit-learn 1.7.2 ở Phase 7–8 | Replay, fault injection và đánh giá AI ngoại tuyến | [C++ host](tools/firmware-replay/README.md) · [Python dependencies](tools/research/phase7/requirements.txt) |

## Phần cứng và Rule Engine V3

| Thành phần | Model/thông số được xác minh | GPIO hoặc giao tiếp | Vai trò |
| --- | --- | --- | --- |
| ESP32 | Board build `esp32dev` | Wi-Fi 2,4 GHz, BLE, UART | Xử lý cảm biến, state machine, provisioning |
| DHT22 | Nhiệt độ °C và độ ẩm tương đối | GPIO18 | Lấy mẫu môi trường và tính xu hướng nhiệt |
| MQ-2 | AO dùng số đếm ADC thô; DO là tín hiệu digital riêng | AO GPIO34, DO GPIO35 | Chỉ báo khí/khói, kiểm ngưỡng và bão hòa |
| Cảm biến Flame | Ngõ digital active LOW, chưa xác minh mã module | GPIO23 | Phát hiện và xác nhận tín hiệu theo thời gian |
| OLED | Driver SH1106G, 128×64, địa chỉ 0x3C | I²C, SDA GPIO32, SCL GPIO33 | Trạng thái và xác thực provisioning |
| Relay bơm và relay quạt | Logic active HIGH; chưa xác minh model, điện áp hoặc công suất tải | Bơm GPIO21; quạt GPIO25 | Đóng/ngắt theo guard và mode |
| Còi | Ngõ điều khiển active HIGH | GPIO19 | Cảnh báo tại thiết bị |
| LED đỏ và xanh | Ngõ trạng thái | GPIO13 và GPIO14 | Báo trạng thái tại chỗ |

[PlatformIO pin map](firmware/include/config.h) · [Arduino IDE pin map](arduino/IotFireSystem_ArduinoIDE/config.h) · [Driver và logic thực thi](firmware/src/main.cpp)

Sơ đồ rút gọn nhóm bốn trạng thái trước xử lý cháy để thể hiện đường ưu tiên chung. Sau các nhánh giữ trạng thái xử lý cháy, firmware xét Flame xác nhận, tổ hợp HIGH_RISK, khí/khói, rồi HOT. HOT vào từ 32 °C khi thỏa điều kiện đo, giữ khi trên 30 °C và thoát tại 30 °C hoặc thấp hơn nếu không có nhánh ưu tiên khác. ADC MQ-2 dùng hysteresis; tín hiệu Flame xác nhận có thể dẫn đến FIRE độc lập với MQ-2. Cutoff bơm 30 giây thuộc logic actuator, không tự đổi FIRE thành POST_FIRE. [Rule Baseline V3](docs/audit/phase-0c/RULE_BASELINE_V3.json) · [33 điều kiện chuyển/giữ](docs/audit/phase-0c/STATE_TRANSITIONS_V3.csv) · [Hàm state machine](firmware/src/main.cpp#L364)

![Sơ đồ bảy trạng thái và các nhóm chuyển của Rule Engine V3](docs/assets/readme/rule-v3-state-machine.png)

<details>
<summary>Mã nguồn Mermaid</summary>

```text
stateDiagram-v2
    direction TB
    state "Trước xử lý cháy" as Monitoring {
        [*] --> NORMAL
        NORMAL --> HOT : Nóng, DHT hợp lệ
        NORMAL --> WARNING : Có khí
        NORMAL --> HIGH_RISK : Đủ tổ hợp
        HOT --> WARNING : Có khí
        HOT --> HIGH_RISK : Đủ tổ hợp
        HOT --> NORMAL : Hết HOT
        WARNING --> HIGH_RISK : Đủ tổ hợp
        WARNING --> HOT : Hết khí, còn nóng
        WARNING --> NORMAL : Hết khí, hết nóng
        HIGH_RISK --> WARNING : Còn khí
        HIGH_RISK --> HOT : Còn nóng
        HIGH_RISK --> NORMAL : Điều kiện hết
    }
    [*] --> Monitoring : Boot thường
    [*] --> FIRE : Phục hồi fence bơm
    Monitoring --> FIRE : Flame xác nhận hoặc hết thời gian HIGH_RISK
    FIRE --> SUPPRESSING : Còn lửa và đủ thời gian
    FIRE --> POST_FIRE : Điều kiện sạch qua mẫu mới
    SUPPRESSING --> POST_FIRE : Điều kiện sạch qua mẫu mới
    POST_FIRE --> FIRE : Flame xác nhận lại
    POST_FIRE --> Monitoring : RESET F11 về NORMAL
```

</details>

Baseline ghi 141 rule và 33 điều kiện chuyển/giữ, gồm boot, hold và guard. Cạnh đi vào POST_FIRE cần mẫu môi trường mới, lửa sạch đủ lâu và khói dưới mức nghiêm trọng. Khi phục hồi fence sau boot, đầu ra bơm bị khóa theo guard. RESET F11 cần dữ liệu DHT hợp lệ và còn mới, điều kiện sạch lửa/khí và xác minh tại chỗ theo hợp đồng lệnh. AUTO/MANUAL chịu các guard an toàn; ví dụ quạt bị chặn ở trạng thái nguy cơ tương ứng. Firmware có cơ chế watchdog và fence bơm khi reboot. F05 lưu sự kiện có giới hạn và chống trùng qua ID; F16 giữ watermark để hạn chế frame cũ. Bằng chứng host xác nhận hành vi logic trong fixture; số đo điện lúc reset, cutoff tại tiếp điểm và độ trễ Flame vẫn còn thiếu. [Parity firmware](docs/audit/phase-0c/FIRMWARE_PARITY_REPORT.md) · [RESET F11](docs/audit/hardware-acceptance/F11_ACCEPTANCE_REPORT.md) · [F16](docs/audit/hardware-acceptance/F16_STAGING_REPORT.md) · [HW‑01–06](docs/research/phase-11/HARDWARE_ACCEPTANCE_FINAL.md)



## Dataset và phương pháp

| Dataset | Nguồn | Quy mô | Đặc trưng và nhãn | Mục đích / split | Giấy phép hoặc phạm vi | Hạn chế |
| --- | --- | --- | --- | --- | --- | --- |
| NIST TN1947 Room | [NIST Data](https://doi.org/10.18434/T4530X) | 72 lượt G1–G4 | Nhiệt, RH, CO, CO₂; nhãn điều kiện nguồn | G1/G2 train, G3 calibration, G4 chọn cấu hình; G5 khóa ngoài benchmark Phase 5 | [Điều khoản NIST](https://www.nist.gov/open/license) | Mốc nguồn theo protocol, thiếu onset cháy độc lập |
| FR4019 | [NIST FR4019](https://www.nist.gov/el/nist-report-test-fr-4019) | 4 workbook pilot Phase 4, 8 lượt ngoài Phase 5 | Nhiệt, RH, aerosol, CO và clock theo kênh; fire/nuisance theo nguồn | Giữ riêng workbook và địa điểm; loại pilot khỏi test Phase 5 | Điều khoản NIST | Đồng hồ thao tác, endpoint 120 s, hiệu năng chuyển miền hạn chế |
| EN54 gas array | [Zenodo](https://doi.org/10.5281/zenodo.5707399) | 98 lượt audit, 727.138 dòng, 52 fire và 46 nuisance | MOX, CO, CO₂, PID, nhãn điều kiện cháy/nhiễu | Giữ theo campaign/run; Large Scale 3 có 20 lượt phân tích chính | CC BY 4.0 | Clock Small Scale chưa phân giải; prefix trùng/mâu thuẫn đã được audit |
| UCI Occupancy Detection (357) | [UCI](https://doi.org/10.24432/C5X01N) | 20.560 dòng, 3 phiên | Nhiệt, RH, CO₂, ánh sáng; occupancy | Dữ liệu nền; tách theo phiên nguồn | CC BY 4.0 | Không có nhãn cháy |
| UCI Gas Sensor Array Drift (224) | [UCI](https://doi.org/10.24432/C5RP6W) | 13.910 phép đo, 10 batch | Feature MOX, lớp khí | Tham chiếu drift; giữ theo batch thời gian | CC BY 4.0 | Thiếu timestamp từng dòng và nhãn cháy |
| UCI 309 | [UCI](https://doi.org/10.24432/C5JS5P) | 180 lượt raw, 36 lượt holdout | MOX và nhiệt/ẩm; pha xả khí | Giữ theo lượt và mixture; benchmark dùng raw | CC BY 4.0 | MOX khác MQ-2; endpoint khí |
| UCI 270 | [UCI](https://doi.org/10.24432/C5MK6M) | 4.364 phép đo test từ 3 batch | Feature MOX native; nhận dạng khí | Holdout theo batch thời gian | CC BY 4.0; metadata kèm điều khoản nghiên cứu | Nguồn mở rộng của UCI 224, không coi là hai cohort độc lập |
| SB112 | [Zenodo](https://doi.org/10.5281/zenodo.6616632) | 44.567 dòng, 5 workbook | CO, khói, flame, LPG/CNG; metadata ngày thu | Kiểm chất lượng/đồng bộ theo sheet/ngày, ngoài canonical train/eval | CC BY 4.0 | Thiếu onset và nhãn per-row độc lập |
| Mendeley Indoor Fire Multi-node | [Mendeley Data v2](https://doi.org/10.17632/npk2zcm85h.2) | 305.304 dòng raw; 19 lượt đối chiếu, 9 node, 1 site | Nhiệt, RH, khí, PM, UV, VOC; 12 fire, 7 nuisance theo nguồn | Tách theo lượt, nhóm node cùng lượt; 7 lượt test Phase 7 đã mở và dùng lại ở Phase 8 | CC BY 4.0 | Một đoạn Cable chỉ có ở raw bị loại; receipt clock; thiếu onset vật lý độc lập |
| AN_TAM_REAL, V2–V4 / AN_TAM_NATIVE | [V2](docs/research/phase-6a/AN_TAM_REAL_V2_DATASET_CARD.md) · [V3](docs/research/phase-6b/AN_TAM_REAL_V3_DATASET_CARD.md) · [V4](docs/research/phase-6c/AN_TAM_REAL_V4_DATASET_CARD.md) | V2–V4 cùng 5.675 frame; V3/V4 bổ sung overlay, V4 có 34 cụm | ADC, DHT, Flame, state, mode, uptime; nhãn yếu, một lượt gas chủ xác nhận | Chẩn đoán native, nhóm theo lượt/session chồng lấn; 0 ca đủ cho supervised fire | Dữ liệu in-house hạn chế | Các phiên bản dùng lại snapshot; nhãn luật và frame nền thiếu ground truth fire/nuisance |
| Digital Twin và transport fixtures | [Twin](tools/digital-twin) · [Fault workload](tools/research/faults.py) | Từng trace/workload có mẫu số riêng | Cảm biến ảo, clock ảo, state/cờ đầu ra và ID sự kiện | Parity, fault injection, tải mô phỏng; chia theo fixture/scenario | Mã và báo cáo theo repository | Không đại diện cho phân bố đám cháy, timing GPIO hoặc năng lực production |

[Nguồn và giấy phép](docs/research/DATASET_LICENSE_REGISTRY.md) · [Danh mục đầy đủ và trạng thái thực dùng](docs/research/phase-9/DATASET_MASTER_CATALOG.csv) · [Manifest](docs/research/DATASET_MANIFEST.json) · [Sàng lọc cohort mới](docs/research/phase-11/HYBRID_AI_INDEPENDENT_VALIDATION.md)

### Thiết kế thực nghiệm và khả năng đối chiếu

| Nhóm | Thiết kế và đối chứng | Mẫu số / chỉ số | Chứng cứ để tái lập |
| --- | --- | --- | --- |
| Kiểm logic | Host harness với reference trace, replay thật được ghép, fixture boot/hold/thiếu cảm biến; thay input advisory trên cùng frame | Frame so khớp, cạnh chuyển, hold và timer ảo | [Coverage](docs/research/phase-9/TWIN_COVERAGE_FINAL.csv) · [Host runner](tools/firmware-replay/run.ps1) |
| Kiểm giao nhận | Cùng input, seed/workload và cửa sổ deadline, đổi chính sách send-once/retry/FIFO/dedup; stress mất MQTT, ACK và áp lực lưu trữ | Unique commit, ACK, duplicate, P95 tick, record đến hạn, live coverage | [Bảng đối chứng](docs/research/RELIABILITY_BASELINE_COMPARISON.csv) · [Tổng hợp benchmark](docs/research/phase-10/FINAL_BENCHMARK_COMPARISON.csv) |
| Kiểm Hybrid | Train/calibration/chọn cấu hình theo cohort. Holdout theo lượt/site/batch, khóa feature/threshold trước lần mở quy định. Cửa sổ theo thời gian chỉ dùng mẫu đã đến; node/cửa sổ cùng lượt không tách split | Precision, recall, F1/macro-F1, PR-AUC, confusion matrix, FPR/FNR, coverage, UNKNOWN; CI theo protocol khi có | [FR4019 protocol](docs/research/phase-5/INDEPENDENT_TEST_MANIFEST.json) · [Phase 7 protocol](docs/research/phase-7/PHASE7_PROTOCOL_LOCK.json) · [Phase 8 lock](docs/research/phase-8/LOCKED_EVALUATION_MANIFEST.json) |
| Robustness | Ablation kênh/PM, duplicate, delay, reorder, clock skew, burst loss; đánh giá chuyển miền theo endpoint từng nguồn | Coverage cùng với lỗi dự đoán, giữ UNKNOWN dương/âm; ABSTAIN không gộp với TN | [Ablation](docs/research/phase-8/FEATURE_ABLATION_STUDY.md) · [Bảng robustness](docs/research/phase-8/ROBUSTNESS_BENCHMARK.csv) |
| Thiết bị thật và production | Đối chiếu ESP32/trace gần ổn định, Wi-Fi/portal/app trên máy thật và quan sát lịch sử chỉ đọc | Bằng chứng từng chức năng, gap record, event và checksum release | [Nghiệm thu phần cứng](docs/research/phase-11/HARDWARE_ACCEPTANCE_FINAL.md) · [Quan sát ổn định](docs/research/phase-11/PRODUCTION_STABILITY_REPORT.md) |

Đơn vị suy luận chính là lượt/fixture hoặc batch theo thiết kế. Hàng dữ liệu và frame lặp trong cùng lượt phục vụ đo chuỗi thời gian. Kiểm định hardware-in-the-loop đầy đủ cho timing và tải còn thiếu; host replay và đối chiếu telemetry thật là hai loại bằng chứng đã có. [Hướng dẫn tái lập tổng hợp](docs/research/phase-9/REPRODUCIBILITY_MASTER_GUIDE.md)

## Đối chiếu công trình liên quan

| Công trình | Twin / mô phỏng | Chịu lỗi | AI | Thiếu dữ liệu | Tách an toàn | Khác biệt và giới hạn so sánh |
| --- | --- | --- | --- | --- | --- | --- |
| P2IM [1] | Binary firmware và mô hình ngoại vi | Ngoài mục tiêu | — | — | — | An Tâm kiểm state, actuator và clock trên logic C++ dùng chung. Hai công trình khác mục tiêu và workload |
| MQTT 5.0 [2] | — | QoS và xác nhận vận chuyển | — | — | — | App ACK của An Tâm sau commit dữ liệu. Tiêu chuẩn dùng để phân biệt lớp giao nhận |
| Carbone và cộng sự [3] | Snapshot trạng thái toán tử | Checkpoint/replay trong dataflow | — | — | — | An Tâm xét queue hữu hạn ở ESP32 và tác động freshness tới advisory, không có benchmark ngang hàng |
| NIST TN1784 / SP965 [4], [5] | Thử vật lý / mô phỏng cháy | — | Báo cháy đa cảm biến và quy tắc tín hiệu | Thích ứng tín hiệu trong phạm vi báo cáo | — | Phương pháp nguồn cho kịch bản cháy/nuisance và cảm biến. An Tâm chưa có đánh giá vật lý tương đương |
| Rubin [6] | — | — | Nền tảng suy luận | Cơ chế dữ liệu thiếu | — | An Tâm báo riêng burst loss, bão hòa và mất kênh thay vì gộp thành một tỷ lệ thiếu |
| Geifman và El-Yaniv [7] | — | — | Selective prediction | Risk–coverage qua từ chối dự đoán | Tại lớp mô hình | UNKNOWN còn phụ thuộc chất lượng, freshness và guard. Chưa có bảo đảm xác suất tương đương |
| Sha, Simplex [8] | — | Kiến trúc có thể tiến hóa | Ngoài mục tiêu | — | Có ranh giới an toàn | Rule V3 giữ toàn quyền điều khiển; An Tâm chưa có chứng minh an toàn hình thức theo Simplex |

Kết quả hiện tại hỗ trợ tính khác biệt về cách kết hợp phép kiểm ở ba lớp trong phạm vi tài liệu đã rà soát. Bảng so sánh theo cơ chế và mục đích, chưa có thí nghiệm cùng điều kiện để xếp hạng các công trình. [Đối chiếu chi tiết](docs/research/phase-11/RELATED_WORK_COMPARISON.md)

## Sản phẩm và nghiệm thu

| Nhóm chức năng | Phạm vi đã có bằng chứng | Trạng thái |
| --- | --- | --- |
| Giám sát, phân loại và quản lý thiết bị | Telemetry, trạng thái/nguy cơ, cờ đầu ra, online/offline, chi tiết thiết bị và lịch sử | REAL, WebSocket xác thực HTTP 101 và sequence tăng trong Phase 10 |
| AUTO/MANUAL và phân quyền | Trạng thái mode, yêu cầu điều khiển/RESET qua REST với role, guard thực thi tại ESP32 | Mã và hợp đồng đã đối chiếu; các phép đo điện HW còn mở |
| Cảnh báo và thông báo | Event/alert, lịch sử và xác nhận, FCM Android | I07 `PASS_OWNER_CONFIRMED` |
| Biểu đồ và giao diện | Nhiệt độ, độ ẩm, MQ-2 ADC, Flame, tốc độ đổi nhiệt °C/s trên Web và Android; 24 giờ, phân trang và cursor Android; theme, VI/EN, linh vật | REAL cho nội dung và thao tác đã quan sát; tooltip tap và offline chart Android chưa nghiệm thu trực tiếp |
| BLE/OLED và Wi-Fi Scan | 3/3 online + 3/3 offline; lưu mạng qua BLE khi điện thoại offline và thấy MQTT/telemetry hồi phục | REAL |
| Multi-WiFi và SoftAP | Profiles theo ưu tiên, portal lưu và phục hồi MQTT ở lượt hai; fallback do chủ dự án kiểm | REAL cho portal; `PASS_OWNER_CONFIRMED` cho fallback; auto SoftAP all-AP-outage `BLOCKED` |
| Vận hành khi mất Internet | Rule Engine chạy cục bộ, cơ chế restore/retry và dedup | Bằng chứng logic/host; phần mất nguồn và timing tải cần đo riêng |

[Ma trận sản phẩm](docs/research/phase-10/PRODUCT_ACCEPTANCE_MATRIX.csv) · [Biểu đồ Web](docs/research/phase-10/CHARTS_ROOT_CAUSE_AND_ACCEPTANCE.md) · [Android 1.3.2](docs/research/phase-11/ANDROID_CHARTS_ACCEPTANCE.md) · [Kết nối](docs/research/phase-11/NETWORK_RECOVERY_FINAL_REPORT.md) · [FCM I07](docs/research/phase-10/FCM_OWNER_ACCEPTANCE.md)

### Giao diện thực tế

![Tab Biểu đồ Web với năm chuỗi dữ liệu](docs/assets/readme/web-charts.png)

*Hình 1. Tab Biểu đồ Web trong nghiệm thu Phase 10. Vùng nhận diện tài khoản đã được che trong ảnh công bố.*

| Dashboard Android | Portal cấu hình và xác thực OLED |
| --- | --- |
| <img src="docs/assets/readme/android-dashboard.png" alt="Dashboard An Tâm trên Android hiển thị trạng thái và dữ liệu môi trường" width="270"> | <img src="docs/assets/readme/softap-portal.png" alt="Giao diện portal cấu hình 2,4 GHz với các trường mã OLED và mật khẩu trống" width="270"> |
| Hình 2. Dashboard Android trong lượt đối chiếu đầu Phase 11. | Hình 3. Ảnh giao diện portal từ bài kiểm Phase 10, trước khi nhập thông tin xác thực. |

![Năm chỉ số trên Android 1.3.2 và bộ lọc 24 giờ](docs/assets/readme/android-charts.jpg)

*Hình 4. Android 1.3.2 hiển thị năm chỉ số thật và ví dụ bộ lọc 24 giờ. MQ-2 dùng ADC thô; đoạn trống là khoảng không có mẫu khớp trong phần hiển thị. Báo cáo Twin và phần cứng bên dưới cung cấp trace, sơ đồ và biên bản kỹ thuật.* [Twin](docs/research/phase-11/DIGITAL_TWIN_VALIDATION_SUMMARY.md) · [Phần cứng](docs/research/phase-11/HARDWARE_ACCEPTANCE_FINAL.md)

### Triển khai và quan sát production

| Thành phần | Phiên bản và mức xác minh | Nguồn |
| --- | --- | --- |
| Web / Firebase Hosting | `main-Q4UV3CQ7.js`, HTTP 200 và SHA-256 trùng bản Phase 10 trong lần đọc ngày 29/12/2026 22:17 UTC | [Web](https://iot-fire-monitoring-85448.web.app/) · [Báo cáo release](docs/research/phase-11/PRODUCTION_RELEASE_REPORT.md) |
| Android | 1.3.2, versionCode 8, `com.iotfire.monitoring`. Release Latest từ `0630678`, APK ký production | [GitHub Release và tệp tải](https://github.com/TranDuyQuang-2005/iot-fire-system/releases/tag/v1.3.2) |
| Firmware | `af01c21`, build đã xác minh qua readback và BLE ở Phase 10 | [Manifest](docs/research/phase-10/PRODUCTION_FIRMWARE_MANIFEST.json) |
| Worker, EMQX, Supabase, FCM | Mốc đầu Phase 11 ngày 29/12/2026 21:35 UTC ghi Worker HTTP 200, 1 phiên MQTT, TLS xác minh và mẫu Supabase mới. FCM kế thừa xác nhận I07 | [Baseline](docs/research/phase-11/PRODUCTION_STABILITY_REPORT.md) · [I07](docs/research/phase-10/FCM_OWNER_ACCEPTANCE.md) |
| Mã nguồn và tài liệu | Nhánh `main` theo GitHub. Tag Android giữ commit build đã nghiệm thu | [Nhánh main](https://github.com/TranDuyQuang-2005/iot-fire-system/tree/main) · [Checklist](docs/research/phase-11/MASTER_PROJECT_CHECKLIST.md) |

**OBSERVATION_PENDING.** Snapshot công khai từ 21:35:40 đến 21:56:40 UTC ngày 29/12/2026. Cửa sổ 48 giờ đủ lúc 21:35:40 UTC ngày 31/12/2026. Một tác vụ Windows đã lên lịch đọc cửa sổ này.

| Chỉ số | Snapshot 21 phút | Phạm vi |
| --- | --- | --- |
| Record đã lưu | 115 | Một thiết bị, bảng SensorReadings |
| Khoảng record P50 / P95 / max | 10.090 / 12.058 / 15.459 ms | 114 khoảng giữa các record, chưa tính đuôi biên |
| Jitter P95 | 1.968 ms | P95 độ lệch tuyệt đối khỏi median của khoảng dương đến 25 s |
| Khoảng trên 25 giây | 0 | Ngưỡng phân tích khoảng record |
| DEVICE_OFFLINE / DEVICE_ONLINE | 0 / 0 | Events từ góc nhìn backend; chưa có cặp để tính phục hồi |
| Timestamp trùng / ID trùng / timestamp lỗi | 0 / 0 / 0 | Các record quan sát được |
| Uptime giảm | 1 | Chưa xác định nguyên nhân, thiếu bằng chứng quy cho watchdog |
| Wi-Fi/MQTT recovery latency hoặc tỷ lệ mất gói | Chưa đo | Cần timestamp từng chặng và mẫu số gói kỳ vọng |

[CSV chỉ số](docs/research/phase-11/PRODUCTION_STABILITY_METRICS.csv) · [Phương pháp và cửa sổ](docs/research/phase-11/PRODUCTION_STABILITY_REPORT.md)



## Cài đặt và tái lập

### Cấu trúc kho mã

| Đường dẫn | Nội dung |
| --- | --- |
| [firmware/](firmware) · [arduino/](arduino) | Hai đích build ESP32 và các cấu hình pin, rule, NVS, Smart Connectivity |
| [frontend/](frontend) · [frontend/android/](frontend/android) | Angular Web, Capacitor và Android native |
| [cloudflare/worker/](cloudflare/worker) | Worker production, hợp đồng API và realtime, middleware và test |
| [backend/](backend) · [docker-compose.yml](docker-compose.yml) | ASP.NET Core/SignalR, cấu hình phát triển và phương án triển khai thay thế |
| [tools/firmware-replay/](tools/firmware-replay) · [tools/digital-twin/](tools/digital-twin) · [tools/research/](tools/research) | Host harness, Virtual ESP32 và pipeline thực nghiệm |
| [docs/audit/](docs/audit) · [docs/research/](docs/research) | Rule audit, dataset, benchmark, báo cáo khoa học và nghiệm thu |

### Development cục bộ

Chuẩn bị Git, Docker Compose, Node.js tương thích với Angular 20 (ví dụ Node 22.12 trở lên trong dòng 22), PowerShell 7 cho script Windows, và PlatformIO/Arduino IDE nếu build firmware. Đối với research harness, dùng toolchain C++17 và Python 3.10 theo phiên bản khóa. [Angular package](frontend/package.json) · [Biên bản build firmware](docs/audit/phase-0c/BUILD_REPRODUCIBILITY_REPORT.md) · [Hướng dẫn Windows](RUN_WINDOWS.md)

```powershell
git clone https://github.com/TranDuyQuang-2005/iot-fire-system.git
Set-Location iot-fire-system
Copy-Item .env.example .env
```

Ở checkout mới, thay toàn bộ giá trị mẫu trong `.env` bằng cấu hình development. Tạo `mosquitto/config/password_file` với các tài khoản local tương ứng. Trên checkout development mới, có thể dùng `mosquitto_passwd` trong image `eclipse-mosquitto:2`. Cờ `-c` chỉ dùng khi tạo tệp lần đầu. Giữ `.env`, file Mosquitto, header credential, CA và signing properties trong phạm vi cục bộ. [Cấu hình local](RUN_WINDOWS.md) · [Biến mẫu](.env.example)

```powershell
docker compose up -d --build
docker compose ps
```

Cấu hình Compose phục vụ Web ở `http://localhost:4200`, backend ở `http://localhost:8082`, MQTT cục bộ cổng 1883 và SQL Server cổng host 1434. Để sửa giao diện với dev server, giữ backend và broker development, giải phóng cổng 4200 nếu container frontend đang dùng cổng đó, rồi chạy từ gốc repository:

```powershell
npm.cmd ci --prefix frontend
npm.cmd start --prefix frontend
```

Proxy frontend trỏ `/api` và `/iotHub` tới backend development. Cấu hình này tách khỏi Worker production. Có thể kiểm tra backend bằng `dotnet build backend/IotFire.Api.csproj`. Với Worker dùng `npm.cmd ci`, `npm.cmd run build` và `npm.cmd test` trong thư mục Worker để kiểm kiểu và bộ test cục bộ. [Proxy](frontend/proxy.conf.json) · [Worker scripts](cloudflare/worker/package.json) · [Backend project](backend/IotFire.Api.csproj)

### Firmware và Android

Build firmware development từ thư mục gốc. Script chuẩn bị giữ header cục bộ hiện có. Với môi trường staging/production chỉ dùng cấu hình đã cấp quyền từ thư mục riêng theo profile tương ứng. Arduino IDE mở sketch cùng cấu hình pin và các thư viện theo phiên bản trong PlatformIO. [Script chuẩn bị](tools/firmware/Prepare-LocalConfig.ps1) · [Sketch](arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino) · [Phiên bản thư viện](firmware/platformio.ini)

```powershell
pwsh -File tools/firmware/Prepare-LocalConfig.ps1 -Profile Development
pio run -d firmware -e esp32dev
```

Các lệnh trên tạo binary. Trước khi thao tác serial, reset hoặc nạp thiết bị thật, cần cách ly độc lập bơm, quạt và còi trong cả reset/ROM boot, xác minh partition và chuẩn bị bản sao NVS/phương án phục hồi. Bảo toàn các hồ sơ Wi-Fi và trạng thái bền đang dùng. [Kế hoạch nghiệm thu phần cứng](docs/audit/phase-0c/HARDWARE_ACCEPTANCE_PLAN.md) · [Manifest firmware](docs/research/phase-10/PRODUCTION_FIRMWARE_MANIFEST.json)

Build Android cần Android SDK 36, JDK tương thích Gradle, và Firebase Android client config riêng của môi trường. Từ thư mục `frontend`:

```powershell
npm.cmd ci
npm.cmd run android:debug
```

Để build release đã cấp phép, dùng `npm.cmd run android:sync` trước `gradlew.bat assembleRelease` từ `frontend/android`. Gradle đọc signing properties ngoài kho qua `IOT_FIRE_SIGNING_PROPERTIES`. APK cập nhật cần đúng package, versionCode phù hợp và cùng chứng thư. Đối với người dùng, GitHub Release cung cấp bản đã ký và tệp SHA-256. [Build Android](ANDROID_APP.md#6-build-và-cài-debug-apk) · [Ký release](ANDROID_APP.md#11-release-signing) · [Bản tải production](https://github.com/TranDuyQuang-2005/iot-fire-system/releases/tag/v1.3.2)

### Digital Twin và nghiên cứu AI

Các lệnh dưới đây dùng để tái lập trong checkout của checkpoint nghiên cứu phù hợp. Thư mục đầu ra phải dành riêng cho lượt tái lập. Tệp fixture cục bộ dùng cấu trúc được ghi trong hướng dẫn Twin; các biến `$dataset7`, `$models7` và `$eval8` lần lượt trỏ đến dữ liệu đã xác minh, model tin cậy và thư mục kết quả mới theo model lock. Dữ liệu hiện trường và một số artifact giới hạn quyền nằm ngoài kho công khai. [Hướng dẫn tổng hợp](docs/research/phase-9/REPRODUCIBILITY_MASTER_GUIDE.md) · [Digital Twin](docs/audit/phase-1a/DIGITAL_TWIN_USER_GUIDE.md) · [Phase 8](docs/research/phase-8/REPRODUCIBILITY_GUIDE.md)

```powershell
# Từ gốc checkout; thay các đường dẫn ví dụ bằng đường dẫn cục bộ.
./tools/firmware-replay/run.ps1 -ArduinoJsonSrc ./vendor/ArduinoJson/src -OutputDir ./local-twin -HostSource twin_host.cpp -CompileOnly
python -B tools/digital-twin/twin.py --host ./local-twin/twin_host.exe --device SIM-demo --scenario ./trace.ndjson --output ./local-twin/timeline.json
python -B tools/digital-twin/verify.py --host ./local-twin/twin_host.exe --out ./local-twin/verify
```

```powershell
python -m pip install -r tools/research/phase8/requirements.txt
python -B -m unittest discover -s tools/research/phase8 -v
python -B tools/research/phase8/robust.py freeze --dataset $dataset7 --artifacts $models7 --out $eval8
python -B tools/research/phase8/robust.py evaluate --dataset $dataset7 --artifacts $models7 --out $eval8
```

Đối chiếu hash và split với manifest trước khi tái lập, dùng model artifact có checksum đáng tin cậy và so kết quả theo đúng cohort/endpoint. Để đọc kết quả có sẵn, ưu tiên [ma trận bằng chứng](docs/research/phase-11/SCIENTIFIC_EVIDENCE_MATRIX.csv), [benchmark tổng hợp](docs/research/phase-10/FINAL_BENCHMARK_COMPARISON.csv), [chỉ mục bằng chứng](docs/research/phase-9/MASTER_EVIDENCE_REGISTRY.csv) và [model lock](docs/research/phase-8/MODEL_LOCK.json). Việc chạy lại trên các lượt đã mở chỉ kiểm tái lập kết quả đã có.

## Giới hạn và điều kiện kiểm chứng

| Hạng mục | Giới hạn hiện tại | Điều kiện để kiểm chứng thêm |
| --- | --- | --- |
| Cảm biến | MQ-2 AO thường chạm rail trong snapshot, không có hiệu chuẩn ppm; kênh Flame/DHT có giới hạn phạm vi đo và chất lượng | Chẩn đoán chất lượng kênh, hiệu chuẩn và đối chiếu cảm biến tham chiếu trong môi trường phù hợp |
| Khái quát hóa và AI | Hybrid thua một số baseline; thiếu cùng lúc nhãn fire/nuisance độc lập, mốc tham chiếu và site phù hợp. AI ngoại tuyến | Holdout chưa mở theo run/site, protocol và mapping khóa trước; đo coverage/false alarms trước khi xét shadow hoặc Edge AI |
| HW-01–03 | Thiếu độ trễ cảm biến đến GPIO, thời gian relay/cutoff vật lý và mức điện trong reset/ROM | Bàn thử cách ly tải và thiết bị đo xác minh |
| HW-04 | Tự chuyển mạng và MQTT do chủ xác nhận; thiếu latency/jitter định lượng | Ghi thời gian đồng bộ ở association, DHCP, MQTT và telemetry |
| HW-05–06 | Chưa đo mất nguồn/ACK, timing và áp lực NVS trên bo thật | Bàn thử có kiểm soát và kiểm lưu giữ ID, ACK, recovery và overflow |
| Smart Connectivity | Lượt SoftAP đầu timeout 39; lượt hai thành công. Auto SoftAP khi tất cả AP mất sóng còn BLOCKED | Cửa sổ được phép kiểm soát tất cả AP thử, bảo toàn hồ sơ và xác nhận recovery |
| Ổn định và tải | Cửa sổ 48 giờ chưa chốt; 100 thiết bị thuộc simulator | Số liệu cửa sổ có biên rõ và benchmark tải đã thiết kế nếu mở rộng sản phẩm |
| An toàn ứng dụng | Nguyên mẫu nghiên cứu chưa có chứng nhận PCCC | Đánh giá kỹ thuật và chứng nhận phù hợp trước khi xét dùng như hệ thống PCCC |

[Giới hạn nghiên cứu](docs/research/phase-11/RESEARCH_LIMITATIONS_FINAL.md) · [Checklist phần cứng](docs/research/phase-11/HARDWARE_ACCEPTANCE_FINAL.md) · [Việc còn mở](docs/research/phase-11/REMAINING_BLOCKERS.md)

## Tài liệu tham khảo

[1] B. Feng, A. Mera, and L. Lu, “P2IM: Scalable and Hardware-independent Firmware Testing via Automatic Peripheral Interface Modeling,” in *29th USENIX Security Symposium*, 2020, pp. 1237–1254. [USENIX](https://www.usenix.org/conference/usenixsecurity20/presentation/feng)

[2] A. Banks, E. Briggs, K. Borgendale, and R. Gupta, Eds., *MQTT Version 5.0*, OASIS Standard, 2019. [OASIS](https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html)

[3] P. Carbone, G. Fóra, S. Ewen, S. Haridi, and K. Tzoumas, “Lightweight Asynchronous Snapshots for Distributed Dataflows,” arXiv:1506.08603, 2015. [arXiv](https://arxiv.org/abs/1506.08603)

[4] T. G. Cleary and A. A. Chernovsky, *Smoke Alarm Performance in Kitchen Fires and Nuisance Alarm Scenarios*, NIST TN 1784, 2013. [DOI](https://doi.org/10.6028/NIST.TN.1784)

[5] T. G. Cleary and K. A. Notarianni, *Distributed Sensor Fire Detection*, NIST SP 965, 2001. [NIST](https://www.nist.gov/publications/distributed-sensor-fire-detection-nist-sp-965)

[6] D. B. Rubin, “Inference and Missing Data,” *Biometrika*, vol. 63, no. 3, pp. 581–592, 1976. [DOI](https://doi.org/10.1093/biomet/63.3.581)

[7] Y. Geifman and R. El-Yaniv, “Selective Classification for Deep Neural Networks,” in *Advances in Neural Information Processing Systems*, vol. 30, 2017. [NeurIPS](https://papers.neurips.cc/paper_files/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html)

[8] L. R. Sha, *A Software Architecture for Dependable and Evolvable Industrial Computing Systems*, CMU/SEI-95-TR-005, 1995. [CMU SEI](https://www.sei.cmu.edu/library/a-software-architecture-for-dependable-and-evolvable-industrial-computing-systems/)

[9] P. Vorwerk *et al.*, “Distance-Based Analysis of Early Fire Indicators on a New Indoor Laboratory Dataset with Distributed Multi-Sensor Nodes,” *Fire*, vol. 6, no. 8, art. 323, 2023. [Bài báo](https://doi.org/10.3390/fire6080323) · [Dataset](https://doi.org/10.17632/npk2zcm85h.2)

[10] J. Fonollosa, I. Rodríguez-Luján, M. Trincavelli, and R. Huerta, “Data set from chemical sensor array exposed to turbulent gas mixtures,” *Data in Brief*, vol. 3, pp. 216–220, 2015. [Dataset UCI](https://doi.org/10.24432/C5JS5P) · [Bài báo dữ liệu](https://doi.org/10.1016/j.dib.2015.02.022)

### Tác giả, giấy phép và hồ sơ dự án

An Tâm được duy trì trong repository của [TranDuyQuang-2005](https://github.com/TranDuyQuang-2005). Thông tin đóng góp theo [lịch sử repository](https://github.com/TranDuyQuang-2005/iot-fire-system/graphs/contributors). Repository hiện chưa có tệp giấy phép cho toàn bộ mã dự án. Các dataset và thư viện theo điều khoản của nguồn tương ứng. [Registry giấy phép dữ liệu](docs/research/DATASET_LICENSE_REGISTRY.md)

[Báo cáo Việt](docs/research/phase-10/RESEARCH_REPORT_VI.md) · [Bản thảo Anh](docs/research/phase-10/RESEARCH_PAPER_EN.md) · [Evidence matrix](docs/research/phase-11/SCIENTIFIC_EVIDENCE_MATRIX.csv) · [Benchmark](docs/research/phase-10/FINAL_BENCHMARK_COMPARISON.csv) · [Dataset catalog](docs/research/phase-9/DATASET_MASTER_CATALOG.csv) · [Model lock](docs/research/phase-8/MODEL_LOCK.json) · [Tổng kết nghiệm thu](docs/research/phase-11/FINAL_PHASE_11_SUMMARY.md) · [Hồ sơ bảo vệ](docs/research/phase-11/COMPETITION_READINESS_REPORT.md)
