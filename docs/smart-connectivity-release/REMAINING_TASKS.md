# Việc còn BLOCKED

1. Xác minh publish telemetry, event, command-response từ bo thật, webhook V3 và ACK của sự kiện thật. CONNECT, SUBACK và API publish trên topic đối chứng đã kiểm.
2. Xác minh điểm ngắt hoặc khóa bảo trì sẵn có bao phủ bơm, quạt và còi, hoặc bằng chứng bảo vệ tương đương suốt reset, ROM boot và nạp. Sau đó mới đọc layout live, backup mới, nạp app và thực hiện HW-01–06 trong điều kiện phù hợp.
3. Xác minh end-to-end với telemetry mới, frame realtime chứa dữ liệu thật, ACK, reconnect và watchdog. Smoke cloud và kiểm asset live đã đạt.
4. Dùng APK đã ký để nghiệm thu điện thoại thủ công. Tiếp tục FCM-01–08 ở Firebase staging, Native WebView, Hybrid, Digital Twin physical parity, tải Angular và thu AN_TAM_REAL có provenance.
5. Duy trì ngân sách flash cho bản sau, kiểm heap đáy, stack, timing và vận hành BLE/SoftAP đồng thời.

Backup, khôi phục và hai migration Supabase production đã hoàn tất. Xem [hồ sơ deploy cloud](PRODUCTION_CLOUD_DEPLOYED.md), [xác minh an toàn phần cứng](HARDWARE_SAFETY_VERIFICATION.md) và [kết quả production mới nhất](PRODUCTION_END_TO_END_REPORT.md).
