# Chính sách F05 hiện hành

Giữ FIFO durable event journal hiện tại, IDs ổn định và ACK theo thứ tự. ACK sai thiết bị, ghi trùng sau retry, mất ACK giữa commit và disconnect đã có bằng chứng host/staging. Telemetry định kỳ và event durable là hai đường khác nhau.

Chưa có phép đo free entries, latency NVS/erase, write amplification, dữ liệu mất khi nguồn tải ngắt hoặc thống kê đủ để đặt chính sách overflow. Gap cần đóng là HW-05 và HW-06 trên bench đủ an toàn và có quyết định về ưu tiên event critical, tổng mất, thời gian phục hồi và bảo toàn guard. Queue model chỉ cho thấy đánh đổi, không dùng kết quả zero-loss ở một cấu hình để đổi production. [NVS pressure](../../audit/hardware-acceptance/F05_NVS_PRESSURE_REPORT.md) · [Khuyến nghị nghiên cứu](../phase-5/F05_FINAL_RESEARCH_RECOMMENDATION.md)
