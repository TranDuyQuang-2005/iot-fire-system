# Chất lượng dữ liệu đã kiểm

| Nguồn | Dòng qua schema | Nhãn và trường thiếu chính |
|---|---:|---|
| UCI Occupancy 357 | 20.560 | 4.750 occupied, 15.810 unoccupied. Nhiệt/ẩm và giờ ghi đủ; giờ gốc không có timezone. Thiếu MQ-2, flame và incident. |
| UCI Drift 224 | 13.910 | Sáu lớp gas, 128 feature MOS tổng hợp. Thiếu timestamp từng dòng, nhiệt/ẩm, flame và incident. |
| An Tâm Twin | 56 | 19 incident, 10 risk, 14 stale, 13 Phase 0B replay. State là nhãn firmware. Mốc local mô phỏng; output vật lý không xác nhận. |
| An Tâm thật | 27 | 12 mẫu UART và 15 mẫu MQTT trong hai cửa sổ đo môi trường bình thường. |

Schema phân biệt null, số 0, invalid, stale và missing timestamp. Pipeline gắn flags duplicate/out-of-order khi metadata đủ, không suy diễn thời gian cho gas drift. Các event có thể thiếu boot/sequence ở payload; khử trùng event dựa sourceEventId. Tỷ lệ missing theo trường, thống kê lớp, phân bố phiên và SHA output có trong `evidence/DATA_STATS.json`. Không loại dòng ở bản chạy hiện tại.

## Bổ sung khi chuẩn bị nghiệm thu

Hai trace `AN_TAM_REAL` vượt qua kiểm schema. UART có 12 dòng thiếu thời gian nguồn, boot ID, epoch và sequence, giữ thời điểm laptop nhận. MQTT có 15 dòng đủ metadata, không phát hiện sequence trùng hoặc đảo thứ tự. Giờ mẫu MQTT nhanh hơn giờ nhận trên laptop 53 giây trong phiên đo. Không có incident ID hoặc lớp cháy. Thống kê và hash từng trace nằm trong hồ sơ nghiệm thu phần cứng.

Đã tải năm workbook SB112 từ Zenodo, đối chiếu checksum do kho phát hành và thống kê **44.567 dòng** từ 5 cảm biến. Các mốc giờ phân tích được có UTC offset. Bốn ngày là các phiên thu, trong đó ba ngày vận hành nền và một ngày có kích thích bench theo metadata. Dữ liệu chưa có bảng liên kết onset độc lập, vì thế không gán mọi dòng ngày thử thành positive. Giữ từng kênh và giờ nguồn, không đồng nhất với MQ-2/Flame của An Tâm. Xem thông số trong `evidence/SB112_DATA_PROFILE.json`. [Nguồn SB112](https://zenodo.org/records/6616632)

Mendeley V1 có metadata 2.900 dòng, bốn nút và nhãn scenario/lượt/cường độ. Trang phát hành xác nhận CC BY 4.0; tệp CSV bị chặn khi tải tự động. Chưa xác minh ranh giới onset, missing và class balance từ raw. [Nguồn Mendeley Data](https://doi.org/10.17632/m85f9h6g9j.1)
