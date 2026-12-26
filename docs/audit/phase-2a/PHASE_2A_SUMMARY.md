# Phase 2A · Chuẩn bị dữ liệu và nghiên cứu

Nhánh `research/an-tam-phase-2a-data` xuất phát từ Phase 1A `8767703d661204d29c0f272a0bd2026ba85ba147`, bao gồm Phase 0C và Baseline V3. Chuẩn hóa và kiểm schema 34.470 dòng PUBLIC_REAL từ UCI và 56 quan sát SIMULATED từ bốn trace firmware. Checkpoint nghiệm thu phần cứng bổ sung 27 quan sát AN_TAM_REAL và lập hồ sơ chất lượng 44.567 dòng nguồn SB112. Chưa huấn luyện model.

UCI Occupancy dùng làm negative-context proxy và nghiên cứu bất thường theo phiên. UCI Gas Drift phù hợp thử bài toán drift theo batch. Cả hai thiếu ground truth cháy để đo dự báo thực tế. Corpus có schema v1, trình tải allowlist, thống kê, tài liệu nguồn và SHA-256. Dữ liệu lớn tái lập từ nguồn bằng script, trace chuẩn hóa nhỏ kèm hồ sơ.

Ba hướng nghiên cứu song song là khả năng chịu lỗi IoT, Twin chạy firmware và AI hỗ trợ rule. Protocol Phase 2B thiết kế đánh giá độc lập theo device/incident/scenario/time và khóa vai trò AI ở mức tư vấn.
