# F02 · Bơm và recovery fence

INHERITED_PASS cho logic cutoff 30 giây, giữ ongoing alarm, không rearm xuyên FIRE/SUPPRESSING, boot phục hồi HOLD và fail-closed khi chưa xác nhận pump fence. Phép đo HW-02/HW-03 tại GPIO/relay chưa có. Bơm, quạt và tải relay được cô lập theo xác nhận của người dùng cho ROM/read-only. Không suy diễn lưu lượng hay thời điểm relay từ telemetry.
