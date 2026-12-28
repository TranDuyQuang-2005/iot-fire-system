# Mức sẵn sàng AI

| Nhóm | Phân loại | Vị trí thích hợp hiện tại |
|---|---|---|
| FULL_SENSOR | RESEARCH_ONLY | Máy chủ nghiên cứu với source đủ modality |
| COMMON_SENSOR | NOT_READY_FOR_DEPLOYMENT | Tái lập offline trên T/RH; thiếu validation độc lập trên phần cứng và calibration ngoài nguồn |
| AN_TAM_NATIVE | OFFLINE_VALIDATED cho chẩn đoán, NOT_READY_FOR_DEPLOYMENT cho supervised fire | Máy chủ nghiên cứu, quan sát quality, rail, gas response và weak agreement |

Không có mô hình SHADOW_READY. Thiết kế shadow tương lai nhận bản sao telemetry có policy freshness, token chỉ đọc, output riêng khỏi safety và khả năng tắt độc lập. Cần cohort mới đủ dương/âm, thresholds khóa, kiểm giới hạn false positive, missed detection, UNKNOWN và calibration trước khi thử shadow. Bộ nhớ và timing Python Phase 8 là nguồn đo host. Edge ESP32 cần profiling flash/heap/WDT và tải đồng thời trên bench; backend cần xem clock, traffic, degree of isolation và quyền truy cập. [Gate Phase 8](../phase-8/DEPLOYMENT_READINESS_ASSESSMENT.md)
