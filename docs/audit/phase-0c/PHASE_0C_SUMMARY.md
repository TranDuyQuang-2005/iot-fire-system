# Phase 0C · Reliability Hardening

Nhánh `fix/an-tam-durable-reliability` được tách tại Phase 0B `0738bb364a84be99bf6b4cb5784447101e81fd1a`. Commit firmware và ứng dụng `e64d87d612f28992e25975fb9043c7719c431e71`. Các commit test và hồ sơ nằm trên cùng nhánh.

| Hạng mục | Kết quả phần mềm | Còn mở |
|---|---|---|
| F02 | Khóa bơm 30 giây và phục hồi sự cố sau reboot. GPIO logic đạt host; trình duyệt giữ cảnh báo sau cutoff. | GPIO, relay và thời gian thực trên ESP32. |
| F05 | NVS journal, ACK theo cặp thiết bị/sự kiện, dedupe và replay lịch sử đạt fixture. | Chính sách áp lực kéo dài, độ bền flash và mất nguồn vật lý. |
| F11 | RESET thủ công với attestation, quyền ADMIN và lấy mẫu lại; host và API loopback đạt. | Native WebView và quy trình xác minh hiện trường. |
| F16 | Watermark đạt PostgreSQL qua hai lần restart và xen kẽ nhiều thiết bị; Worker đạt Vitest. | SQL Server runtime và nhiều instance trong staging. |

Build Arduino CLI và PlatformIO đều thành công với fixture. Registry ghi NEW_PASS 42 / REGRESSION_PASS 15 / UNVERIFIED 2 / POLICY_APPROVAL_REQUIRED 1 / INHERITED_PASS 6. Dòng Worker gộp 19 tests. Bằng chứng chi tiết gồm 34 kiểm tra host, 13 ca loopback và 6 ca trình duyệt. Sáu ca kế thừa giữ nguồn Phase 0B. Test không có kết quả mới giữ trạng thái tương ứng.

Bảy state, 32/30°C và ngưỡng phát hiện cháy giữ theo baseline. Dashboard và native app dùng mã giao diện hiện có với thêm xác nhận RESET và lý do reboot hold. Tách lần chạy host, integration và nghiệm thu trong registry.
