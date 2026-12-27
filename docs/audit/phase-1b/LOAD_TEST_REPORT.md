# Load test staging · tám lượt

Windows `win32 10.0.26200`, AMD Ryzen 7 7840HS w/ Radeon 780M Graphics, 16 logical CPU, RAM 16309932032 B, Node v22.20.0. Aedes 0.51.3, MQTT.js 5.18.1, Embedded PostgreSQL 19.0.0-beta.20, ASP.NET net9.0, SignalR JS 8.0.7. Có 4 listener SignalR tenant qua các lượt tải; MQTT n+1 connections gồm device và backend.

| N | Lượt | Telemetry/s | Event/s | Telemetry E2E P95 ms | MQTT PUBACK P95 ms | Backend receipt→SignalR P95 ms | Đọc SQL P99 ms | CPU ASP.NET ms | RSS ASP.NET B |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 8.41 | 7.05 | 256.72 | 3.70 | 146.77 | 3.09 | 1171.88 | 140509184 |
| 1 | 2 | 21.62 | 21.10 | 30.72 | 1.12 | 24.00 | 0.92 | 906.25 | 148172800 |
| 5 | 1 | 62.33 | 53.19 | 54.64 | 3.15 | 4.63 | 0.99 | 1187.5 | 154591232 |
| 5 | 2 | 100.23 | 104.78 | 34.32 | 2.92 | 1.20 | 2.19 | 750 | 166453248 |
| 20 | 1 | 140.80 | 114.65 | 137.92 | 6.05 | 0.42 | 2.75 | 1000 | 181555200 |
| 20 | 2 | 159.47 | 111.46 | 108.93 | 9.30 | 0.31 | 1.40 | 546.88 | 180523008 |
| 100 | 1 | 161.69 | 168.63 | 652.94 | 29.77 | 1.87 | 1.15 | 3031.25 | 153231360 |
| 100 | 2 | 203.41 | 182.04 | 496.34 | 17.45 | 0.00 | 1.35 | 2140.63 | 148803584 |

Ba phân vị P50/P95/P99 của truy vấn PostgreSQL watermark, MQTT publish, event ACK và SignalR có trong `evidence/LOAD_METRICS.json`. SQL measure là lượt đọc từ driver, chưa tách commit write latency. SignalR latency tính từ receipt của ASP.NET nên có xử lý backend. CPU bao lượt đo; RSS không là peak. DB size đo cuối lượt, tăng dần theo cùng DB. Ca fault command latency 288.19 ms gồm chèn response sai device và thời gian chạy Twin host trước ACK đúng.

Phase 1A 100 thiết bị đo 61,23 telemetry/s bằng SQLite + dispatch in-process và event pattern khác. Phase 1B 100 thiết bị đo 161.69 / 203.41 telemetry/s qua transport và các batch chờ receiving; không so tỷ lệ như cải thiện/suy giảm cùng một benchmark. Không đặt SLO từ loopback.
