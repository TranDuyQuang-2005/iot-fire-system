# Theo dõi nghiên cứu An Tâm

| Hạng mục | Bằng chứng và điều kiện còn thiếu |
| --- | --- |
| Kiến trúc IoT chịu lỗi | Bổ sung chuyển mạng theo ưu tiên, mở lại cấu hình có giới hạn, đổi mạng cục bộ có PoP và giữ tín hiệu trạng thái Wi-Fi/MQTT riêng. Ma trận SC chỉ ghi PASS trong phạm vi host, build hoặc rà mã tương ứng. |
| Digital Twin physical parity và Hybrid Multi-device | Giữ báo cáo HW hiện có và mốc mô hình host. Chưa đối chiếu firmware mới với mẫu bo thật hoặc ghi thêm số đo nhiều thiết bị. |
| Tải Angular | Build production ghi initial 764,19 kB raw và 200,70 kB transfer ước tính. Màn hình kết nối được lazy load 16,94 kB raw và 5,02 kB transfer ước tính. CPU, bộ nhớ, long task và Native WebView cần đo runtime. |
| NVS và F05 | Giữ vùng và namespace checkpoint, sẵn phép thử bàn cách ly cho mất nguồn giữa bản ghi và journal/staging đầy. Chưa thực hiện tải ghi endurance hoặc đo p99 khi radio hoạt động. |
| AN_TAM_REAL và Phase 2B | Quan sát COM7 staging là chẩn đoán kết nối, không gán nhãn cháy. Cần mẫu đồng bộ UART/MQTT mới, ground truth độc lập và split theo deployment trước khi huấn luyện hoặc xác nhận kết quả dự báo. |
| FCM-01–08 | Chờ nghiệm thu trên điện thoại của chủ dự án với Firebase staging. |

Các báo cáo kế thừa nằm trong `docs/audit/hardware-acceptance/`, `docs/audit/phase-1b/` và `docs/audit/phase-2a/`.
