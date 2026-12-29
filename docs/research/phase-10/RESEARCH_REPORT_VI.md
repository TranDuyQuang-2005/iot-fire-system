# Báo cáo nghiên cứu An Tâm

## Tóm tắt

Nghiên cứu kiểm định việc bảo toàn dữ liệu IoT, tư vấn theo độ tin cậy cảm biến và kiểm tra firmware trong một pipeline ngoại tuyến. Kết quả chính là phép chuyển nguồn được khóa trước từ TN1947 sang tám lượt FR4019. Cấu hình Hybrid đạt F1 0,500 trên mẫu sạch và F1 0 khi lỗi phối hợp. Hai ca Twin xác minh cutoff và RESET trong harness. Thử nghiệm queue cho thấy ưu tiên mất sự kiện nghiêm trọng và mất tổng có đánh đổi. Các phase sau mở rộng dữ liệu thực, thử đặc trưng phù hợp phần cứng và đối chiếu coverage dưới lỗi trễ. Phase 9 ghi nhận kết nối production và FCM một điện thoại, đồng thời giữ ranh giới kiểm định độc lập và phần cứng.

## Vấn đề và câu hỏi

Ba hướng nghiên cứu tập trung vào tái lập logic firmware, độ tin cậy của dữ liệu theo đường truyền và khả năng giữ coverage trong khi duy trì Recall và báo nhầm thấp. Kết quả Phase 4 tạo giả thuyết rằng giữ gói đến hạn giúp AI. Phase 5 kiểm tra lại trên nguồn mới và giữ kết quả trái chiều. [Câu hỏi](../phase-5/FINAL_RESEARCH_QUESTIONS.md) · [Related Work](../phase-5/RELATED_WORK_FINAL.md)

## Thiết kế thí nghiệm

Khoá dữ liệu nguồn, tập phân chia, code, trọng số, cost, threshold và phương pháp metric. Dùng G1–G2 fit, G3 calibration và G4 chọn ngưỡng. Đọc tám workbook FR4019 sau khi có manifest. Cohort không gồm bốn workbook Phase 4 đã dùng khảo sát. Nhiệt độ và RH là hai kênh có đơn vị chung. Timestamp chấm theo nguồn, không lùi thời gian để tương đương onset. [Manifest](../phase-5/INDEPENDENT_TEST_MANIFEST.json) · [Ma trận đặc trưng](../phase-5/FEATURE_COMPATIBILITY_MATRIX.csv)

## Kết quả AI và dữ liệu

Đối chứng kiểu V5 dùng kiến trúc tương đương nhưng trọng số fit trong nhiệt–ẩm NIST. Phase 5 trên sạch giảm 2 false positives so với RF và tăng 2 false negatives. Dưới lỗi phối hợp giữ 100% coverage và Recall 0. Hiệu chỉnh cải thiện Brier trong lỗi phối hợp so với V5-style, kết quả sạch kém hơn. Báo AP, PR‑AUC, confusion và khoảng bootstrap tách theo run. Small Scale vẫn BLOCKED cho corrected evaluation, dù cadence counter 10 Hz phù hợp hơn về bậc thời lượng. [Kiểm định](../phase-5/INDEPENDENT_VALIDATION_REPORT.md) · [Đồng hồ](../phase-5/EN54_TIMEBASE_VALIDATION.md)

## Kết quả chịu lỗi và Twin

Với 32 slot, ưu tiên tĩnh giảm số sự kiện nghiêm trọng mất trong outage dài từ 4 còn 0, tổng mất tăng từ 49 lên 55. Reboot ở giữa commit và ACK làm mất 6 ACK đang truyền trong fixture; retry idempotent giữ kết quả độc lập theo ID. Trong mô phỏng FR4019, durable FIFO giữ nhiều gói đến hạn hơn send-once nhưng không làm tăng F1 Hybrid. C++ host chạy 50 frame, cutoff ảo đúng 30.000 ms, xác minh tách ba pha RESET và 200 lần đối chiếu advisory. [Queue](../phase-5/FAULT_TOLERANCE_FINAL_EVALUATION.md) · [Twin](../phase-5/TWIN_SAFETY_INVARIANTS.md) · [Tích hợp](../phase-5/INTEGRATED_EXPERIMENT_REPORT.md)

## Thảo luận và phạm vi kết luận

Nghiên cứu đủ bằng chứng cho một bản thảo pilot về phương pháp, ranh giới điều khiển và chuỗi dữ liệu causal. Kết quả chưa hỗ trợ ưu thế Hybrid chuyển miền, hiệu quả dự báo trước onset hoặc thay F05. Cần cohort đa site có nhãn và mốc onset độc lập, cùng bench an toàn nếu mở rộng tuyên bố sang ESP32 thật. Cả kết quả bất lợi và giới hạn timing được lưu trong báo cáo và bảng gốc. [Giới hạn](../phase-5/RESEARCH_LIMITATIONS.md) · [Tái lập](../phase-5/EXPERIMENT_REPRODUCIBILITY.md)

## Các kết quả mở rộng Phase 6–9

### Research questions và Related Work

Ba câu hỏi xuyên suốt là mức tái lập guard khi dùng cùng firmware, tác dụng của durable delivery đối với feature còn mới và recall/báo nhầm của Hybrid khi modality mất hoặc đổi miền. Công trình mảng điện trở khí EN‑54, thí nghiệm NIST và mạng node Mendeley tạo các đối chứng theo campaign. Nghiên cứu selective classification và uncertainty under shift cung cấp khung coverage/abstention. End-to-end ACK và firmware emulation là cơ sở cho thí nghiệm tách đường điều khiển. [Các nguồn và phạm vi](../phase-9/FINAL_RELATED_WORK.md)

### Research gap, kiến trúc và phương pháp

Số gói có mặt trong lịch sử chưa cho biết gói nào kịp decision hoặc sensor nào còn dùng được. Kết quả inference cũng chưa nói gì về state, cutoff hay RESET tại firmware. Kiến trúc dùng fault-tolerant transport → quality → causal advisory, đi song song C++ Twin để kiểm trace. Rule V3 giữ state và output hiện hành. Native, COMMON_SENSOR và FULL_SENSOR giữ riêng theo đại lượng đo. Mỗi cửa sổ quyết định ghi deadline, age, provenance và trạng thái abstention. [Kiến trúc](UNIFIED_RESEARCH_ARCHITECTURE.md)

### Dataset và thiết kế thực nghiệm

Phase 6 phục hồi 5.675 frame, 34 cụm có telemetry, 21 nhóm mô tả và một lượt gas I123 do chủ dự án xác nhận. UCI 309 tách theo 36 run, UCI 270 giữ ba batch sau cùng. Mendeley đối chiếu 19 lượt hai phiên bản, 12 fire, 7 nuisance, một site và chín node. Các bản cùng một trial và các node ở cùng partition. Tập được khóa trước tối ưu trong Phase 7. Phase 8 dùng lại bảy lượt đã mở để nghiên cứu lỗi và mapping, chỉ là exploratory. Không thêm nhãn cháy cho V4 hoặc nối các đơn vị ADC/CO/PM. [Danh mục](DATASET_EVIDENCE_MATRIX.csv)

### Digital Twin evaluation

Phase 3 xác minh 73/73 frame so trực tiếp. Phase 4 thêm 8 dòng chuyển còn thiếu trong harness và kiểm 243/243 đối chiếu advisory. Phase 5 đo cutoff 30.000 ms trên clock ảo, RESET stale và thiếu xác minh bị từ chối. Phase 6 replay lịch sử có sai lệch do receipt clock/prehistory. Phase 7 chạy bốn projection T/RH. Phase 8 dùng 150 đối chiếu frame/advisory và 9 frame fixture mới. Phase 9 phát hiện CP210x COM7 nhưng giữ cổng đóng, không bổ sung parity đầu ra vật lý. [Tổng hợp Twin](DIGITAL_TWIN_FINAL_EVALUATION.md)

### Fault tolerance và thí nghiệm tích hợp

Commit 816 so với 672 trong Phase 5 không refit và không nâng F1 do mất RH. Đợt Phase 8 ngắt 60 giây, durable FIFO mang 316 commit tới hạn so với 295 của send-once, nhưng cả hai không có frame đủ mới và 7/7 UNKNOWN. Phase 4 EN‑54 có hiệu ứng tích cực trên đúng workload và Phase 5 có đánh đổi mất critical với tổng mất ở queue đầy. Trên production Phase 9, MQTT session, vòng ghi Supabase và WS được quan sát thật. Những kết quả host không thay F05. [Tổng hợp chịu lỗi](FAULT_TOLERANCE_FINAL_EVALUATION.md)

### Hybrid AI evaluation, ablation và null results

UCI 309 so pha thả khí, RF F1 0,892 và Hybrid 0,866, thiếu ba kênh Hybrid vẫn chấm 100%. UCI 270 macro-F1 Hybrid 0,407 sạch và 0,290 khi thiếu bốn kênh, coverage 84,8%. Hai nhiệm vụ đo khí khác endpoint fire. Trong Mendeley Phase 7, full Hybrid 4/4 fire tại +120 s, bỏ PM còn 2/4. Trong Phase 8, T/RH F1 0,889 trên bảy lượt cũ, trễ tăng coverage 0/7 lên 7/7 với một nuisance bị báo. Burst loss vẫn 7/7 UNKNOWN. FR4019 Phase 5 F1 sạch 0,500 và không tìm thấy fire dương khi lỗi phối hợp dù coverage 100%. V4 chỉ đồng thuận 3/3 frame WARNING trong một lượt gas. [Bảng mô hình](FINAL_BENCHMARK_COMPARISON.csv)

### Thảo luận, threats to validity và giới hạn

Bằng chứng hỗ trợ phương pháp replay có kiểm hash, chấm cùng deadline và định lượng coverage cùng âm tính giả. Hiệu ứng durability và fallback thay đổi theo độ mới và modality; null results làm rõ điều kiện áp dụng. Tập một site, cỡ sample test nhỏ, clock nhận, khác bố trí đo và nhãn yếu V4 hạn chế suy luận. Mốc onset vật lý, field false alerts, relay timing, NVS wear và ESP32 profiling vẫn thiếu. Không có mô hình SHADOW_READY trong Phase 9. [Giới hạn](../phase-9/RESEARCH_LIMITATIONS.md)

### Kết luận cập nhật và tài liệu tham khảo

Công trình hỗ trợ nghiên cứu ngoại tuyến và kiểm chứng tách đường safety, chưa có bằng chứng để kết luận Hybrid thắng khi chuyển miền hoặc dự báo cháy sớm. Tiếp tục nghiệm thu sản phẩm theo ma trận Phase 9 và khóa dữ liệu mới nếu sau này có một campaign độc lập. Các nguồn được truy xuất qua DOI và registry. [Related work và references](../phase-9/FINAL_RELATED_WORK.md) · [Bằng chứng nghiệm thu](../phase-9/MASTER_EVIDENCE_REGISTRY.csv)

## Kết quả hợp nhất và phạm vi nghiệm thu Phase 10

Firmware Rule V3 quyết định tác động tại chỗ. Digital Twin tái lập logic bằng mã C++ dùng chung. Kiến trúc chịu lỗi phân biệt ACK, commit và hạn dùng của dữ liệu. Hybrid đánh giá mức hữu ích của dữ liệu và có thể trả UNKNOWN.

Ở cấp host, 73/73 frame đã căn chỉnh khớp trong năm trace không phân đoạn. Thử timer cho cutoff đúng 30.000 ms theo đồng hồ ảo. Kết quả thật hiện có 15/15 frame ở trạng thái gần ổn định khớp cờ, trong khi hồ sơ replay khác ghép được 42/44 cửa sổ. Độ trễ và mức điện của relay cần đo chuyên biệt. [Twin](DIGITAL_TWIN_FINAL_EVALUATION.md)

Ở mô phỏng mất phiên MQTT, gửi một lần commit 27/33 sự kiện, kiến trúc bền vững với nhận idempotent commit 33/33. Với 32 slot ở kịch bản mất mạng dài, giữ chỗ tĩnh giảm mất nghiêm trọng từ 4 xuống 0 và tăng mất tổng từ 49 lên 55. Phiên mạng hồi phục có thể làm dữ liệu đến đủ mà vẫn quá cũ cho quyết định. [Chịu lỗi](FAULT_TOLERANCE_FINAL_EVALUATION.md)

Trong bảy lượt Mendeley đã mở, COMMON_SENSOR đạt F1 0,889. Khi trễ gói, fallback tăng coverage từ 0/7 lên 7/7 với một báo nuisance. Mất gói kéo dài giữ 7/7 UNKNOWN. AN_TAM_NATIVE đồng thuận 3/3 frame WARNING trong một lượt gas, bằng chứng chỉ phù hợp chẩn đoán ngoại tuyến. Phase 10 chưa có tập dương/âm độc lập, nên Shadow Mode còn chặn. [Hybrid](HYBRID_AI_FINAL_EVALUATION.md)

Các kiểm tra kết nối thật Phase 10 là bằng chứng vận hành của một ESP32, một điện thoại và các cửa sổ quan sát nêu trong [nghiệm thu production](PRODUCTION_END_TO_END_REPORT.md).
