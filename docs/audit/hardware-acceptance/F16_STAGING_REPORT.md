# F16 · Epoch, sequence và staging

Kế thừa loopback PostgreSQL restart, giữ watermark, duplicate/out-of-order, command TIMEOUT và ACK muộn. Stage hiện tại có registry REAL_DEVICE và SIM riêng. Đã kiểm dữ liệu thực vào watermark. Chưa lặp reboot/duplicate mạng trên bo thật. SQL Server và Worker đồng ingest chưa được mở cho bench lần này.

Telemetry ở broker cho thấy ESP32 nhanh hơn đồng hồ laptop 53 giây. Trước khi hiệu chỉnh, API staging loại frame vượt cửa sổ độ mới 10 giây. Tham số hiệu chỉnh giờ ±300 giây dành cho runner staging, tác động tới phép kiểm độ mới riêng với device đã đăng ký. Dữ liệu giữ cả sample time từ ESP32 và receive time từ laptop.
