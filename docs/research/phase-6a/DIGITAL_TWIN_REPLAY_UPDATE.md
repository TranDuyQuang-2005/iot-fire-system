# Replay lựa chọn từ lịch sử

Dùng C++ host lưu từ Phase 3, đối chiếu cây firmware với checkpoint trước Phase 6A. Chọn hai đoạn AUTO có telemetry cùng nhóm uptime/gap, gồm một lượt gas có xác nhận (I123) và một cụm có cờ Flame lịch sử (I095). Giữ các mẫu thực, dùng thời điểm Supabase nhận để đặt bước và giữ đầu vào giữa hai điểm trên host; phương pháp giữ bước chỉ nằm trong replay mô phỏng. Hai lần chạy mỗi fixture cho trace giống nhau.

| Fixture | Mẫu giữ | Frame host | State khớp +50 ms | State khớp +2.100 ms |
|---|---:|---:|---:|---:|
| I123 gas | 13 | 68 | 8/12 | 13/13 |
| I095 Flame | 24 | 48 | 20/23 | 20/24 |

I123 kích hoạt WARNING và phục hồi NORMAL trong C++ host. Ở +2.100 ms quạt và bơm khớp 13/13, còi 12/13. I095 đi qua FIRE và POST_FIRE, đồng thời host có HOT ở nền nhiệt trên 32°C, trong khi trace cũ có NORMAL. Ở +2.100 ms quạt 21/24, bơm 23/24, còi 6/24. Hai cách căn thời gian được báo vì lịch sử thiếu clock lấy mẫu trên thiết bị. Khác biệt còn có thể tới từ prehistory, lệnh, phiên bản firmware cũ hoặc điều kiện hold của fixture. Không coi replay là phép đo timing/physical parity mới. Các gap thực được thống kê để thiết kế fixture mất dữ liệu; không lặp baseline F05 hoặc thay sản phẩm.
