# Chất lượng dữ liệu đã kiểm

| Nguồn | Dòng qua schema | Nhãn và trường thiếu chính |
|---|---:|---|
| UCI Occupancy 357 | 20.560 | 4.750 occupied, 15.810 unoccupied. Nhiệt/ẩm và giờ ghi đủ; giờ gốc không có timezone. Thiếu MQ-2, flame và incident. |
| UCI Drift 224 | 13.910 | Sáu lớp gas, 128 feature MOS tổng hợp. Thiếu timestamp từng dòng, nhiệt/ẩm, flame và incident. |
| An Tâm Twin | 56 | 19 incident, 10 risk, 14 stale, 13 Phase 0B replay. State là nhãn firmware. Mốc local mô phỏng; output vật lý không xác nhận. |
| An Tâm thật | 0 | Chưa thu tập riêng. |

Schema phân biệt null, số 0, invalid, stale và missing timestamp. Pipeline gắn flags duplicate/out-of-order khi metadata đủ, không suy diễn thời gian cho gas drift. Các event có thể thiếu boot/sequence ở payload; khử trùng event dựa sourceEventId. Tỷ lệ missing theo trường, thống kê lớp, phân bố phiên và SHA output có trong `evidence/DATA_STATS.json`. Không loại dòng ở bản chạy hiện tại.
