# F16 · Watermark bền vững trên staging

E2E dùng PostgreSQL đúng đường ghi và SignalR. Bỏ seq trùng/cũ, tiếp nhận boot mới đúng epoch, giữ watermark qua restart PostgreSQL và backend. Legacy thiếu metadata hoạt động trước nguồn ordered; downgrade sau upgrade không thay giá trị. TIMEOUT cuối không bị đổi bởi ACK muộn. Command sai device không sửa record.

Ở staging mốc `AcceptedAt` là timestamp backend, không biểu thị thời gian sensor. Khi bo đổi hoặc mất NVS epoch, cấp identity mới hoặc reset watermark trong workflow có audit và drain nguồn cũ. Bài chạy dùng một fixture sạch cho legacy; không có thử thay bo thật.

SQL Server có migration Phase 0C nhưng môi trường chạy chưa có instance thử. Cloudflare Worker có Vitest và guard prefix SIM. Chưa chạy cùng ASP.NET trên một thiết bị qua hai đường ingest trong stage; nguy cơ phát trùng realtime khi dùng hai consumer vẫn cần xác minh trước triển khai.
