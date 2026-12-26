# F05 · Áp lực và số đo NVS

Hiện có 32 slot NVS và 32 staging RAM. Số đo kế thừa từ host Phase 0C là 128 B/bản ghi, 4.168 B cho object journal. Mô phỏng append thành công phát sinh một thao tác lưu record và ACK xóa một slot; MQTT retry không ghi lại. Đây là số gọi theo API trên host.

| Chỉ số HW-06 | Kết quả |
|---|---|
| Free entries NVS và sector usage/GC | Chưa đo |
| Append/erase p50/p95/max, local tick/độ trễ dưới tải | Chưa đo |
| Capacity 32/32, case ACK trước/sau mất nguồn, corruption | Kế thừa host; vật lý chưa đo |
| RAM tĩnh / flash | Kế thừa hai build ở Phase 0C; chưa đo heap/runtime. |
| Queue pressure, số lần bỏ event mới, thời điểm mất nguồn trước commit | Tách nhóm khi thu bench trace; chưa có tỷ lệ vật lý. |

Ghi số event tạo, số bắt đầu ghi, commit, ACK, erase, full, lỗi I/O và thời điểm mất nguồn. Tách không đủ chỗ, lỗi ghi và staging mất nguồn. Dùng cùng kịch bản nhàn và tải, thống kê theo lượt/firmware. Giữ giới hạn tuổi thọ, không thực hiện test wear phá hủy.
