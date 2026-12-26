# Kiến trúc Rule và AI hỗ trợ

Rule firmware quyết định state, pump cutoff, RESET và actuator. Backend research nhận bản sao telemetry dùng inference shadow. Output riêng mang device và time, risk score, version, horizon, confidence và age. Chỉ người dùng có quyền xem. Không cấp principal hoặc API permission để gọi MQTT command, sửa firmware config hoặc ghi đè trạng thái.

Khi model mất dữ liệu, score quá cũ hoặc drift, đóng luồng tư vấn và ghi telemetry model. Quy trình phát hành riêng cho model. Edge là ứng viên sau khi đo RAM/flash/tick và có quyết định chủ dự án. Phase 2A chỉ có thiết kế.
