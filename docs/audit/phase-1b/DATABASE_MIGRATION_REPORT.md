# Migration và rollback staging PostgreSQL

Runner tạo PostgreSQL dùng một lần, chạy EF migrations bằng startup. Sau đó áp dụng `tools/phase-1b/tenant-up.sql` trong phạm vi DB fixture, rollback `tenant-down.sql`, xác minh schema bị gỡ và áp dụng lại. Schema tách Home/Room/Membership/Device/Audit. PostgreSQL quyền PUBLIC trên schema bị thu hồi.

Migration mới chỉ chạy được qua script stage, không nằm trong chuỗi EF tự động của production. Chuyển phòng dùng transaction/câu lệnh nguyên tử và audit. Project một thiết bị mặc định giữ API cũ ngoài profile. Nếu triển khai thử dữ liệu staging có giá trị, export mapping và audit trước rollback vì down xóa dữ liệu của schema staging. Chưa chạy SQL Server runtime hoặc HA. Phần kiểm tra khả năng reconnect PostgreSQL trước/sau restart có trong F16.
