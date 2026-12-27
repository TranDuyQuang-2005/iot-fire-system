# F02 · Xác minh bơm và GPIO

Kế thừa bằng chứng host Phase 0C về giới hạn 30.000 ms, cùng timer xuyên trạng thái, không bật lại sau reboot và giữ cảnh báo. Firmware yêu cầu xác nhận ghi pump fence trước cạnh ON. Khi NVS không xác nhận, logic phải giữ bơm OFF trong khi tiếp tục tính state cháy.

HW-02/HW-03 chưa chạy. Trên bàn thử đã duyệt, đo cạnh đồng thời cho logic, GPIO và relay từ lúc bật qua cutoff, rồi đo trong chuỗi báo cháy kéo dài, lệnh lặp, mất mạng và reboot. Ghi trạng thái alarm riêng khỏi cờ pump. Theo dõi relay ở thời điểm boot và thử hai artifact nếu được cho phép. Chỉ ghi hoạt động bơm khi quan sát được an toàn. Chưa có số liệu thời điểm GPIO, relay, hoạt động bơm hoặc lưu lượng.
