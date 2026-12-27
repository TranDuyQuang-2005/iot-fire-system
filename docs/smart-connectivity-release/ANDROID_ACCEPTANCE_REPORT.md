> Hồ sơ kế thừa từ checkpoint 599765c. Luồng tự mở phiên, Android 1.3.0 và kết quả mới được ghi trong [báo cáo provisioning](AUTOMATIC_PROVISIONING_REPORT.md) và [ma trận nghiệm thu](WIFI_BLE_ACCEPTANCE_REPORT.md).

# Nghiệm thu Android

Đã build và ký APK 1.2.0 (5) cho môi trường production. Package com.iotfire.monitoring, chứng thư trùng checkpoint chính thức, tài sản Angular khớp build cuối, kiểm không thấy endpoint staging. SHA-256 e0d3da569200795a44340b9312cd51efc7b24ac708b319a0312af40d1e4c4d5e.

Bản kế tiếp được lựa chọn là 1.2.0 (versionCode 5), giữ package com.iotfire.monitoring. Không dùng USB/ADB với Android trong phiên này. Cần nghiệm thu thủ công trên máy thật sau khi bo có bản firmware tương ứng.

| Kịch bản | Trạng thái |
| --- | --- |
| Cài đè giữ dữ liệu, đăng nhập, dashboard, Native WebView | Chưa thực hiện |
| Nearby/Location permission, quyền bị từ chối, Bluetooth bật/tắt | Chưa thực hiện |
| Quét chọn đúng thiết bị, xác minh PoP, quét Wi‑Fi | Chưa thực hiện |
| Mật khẩu đúng/sai, reconnect, chạy nền, nhiều ESP32 | Chưa thực hiện |
| Telemetry mới, WebSocket, stale/offline | Chưa thực hiện |
| FCM-01–08 trên Firebase staging | Chưa thực hiện |
| Hiệu năng Angular/Android theo kịch bản thực | Chưa thực hiện |
