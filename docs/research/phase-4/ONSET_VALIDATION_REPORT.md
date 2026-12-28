# Sổ mốc và nhãn độc lập

| Nguồn | Mốc có thể đối chiếu | Mốc còn thiếu |
|---|---|---|
| EN‑54 | Điều kiện fire/nuisance do tác giả thiết lập. Hướng dẫn phân biệt lấy nền, đưa mẫu, cấp nhiệt/glow và thử tác nhân gây nhiễu. | Chưa có log thời điểm thao tác/onset liên kết cụ thể với từng dòng ở cả 98 lượt. Đầu file là mốc thu nhận dùng trong benchmark. |
| FR4019 MHN06/22 | Bật và tắt toaster theo hình thí nghiệm. | Không có onset cháy độc lập và đây là lượt nuisance. |
| FR4019 MHN40 | Igniter on ở 0 s và tác giả ghi nhận chuyển thành flame ở 798 s. | Mốc bắt đầu smolder trước khi có flame. |
| FR4019 MHN41 | Igniter on ở 0 s và tài liệu ghi dừng khoảng 800 s. | Thời điểm bắt đầu hay chấm dứt smolder theo đồng hồ độc lập. |
| AN_TAM_REAL | Timestamp nhận, timestamp nguồn có ở realtime, state V3 do sản phẩm sinh ra. | Nhãn cháy vật lý. |
| TN1947 | Nhãn điều kiện theo lượt kế thừa. | Căn onset độc lập theo lượt cho protocol hiện tại. |

Chưa tính lead time, delay và false alarms/giờ do thiếu mốc onset và thời lượng quan sát thích hợp. Mốc flame 798 s có thể dùng trong nghiên cứu riêng về chuyển sang flaming khi có thêm lượt phù hợp và protocol khóa. [Nguồn FR4019](https://www.nist.gov/el/nist-report-test-fr-4019) · [Nguồn EN‑54](https://doi.org/10.5281/zenodo.5707399)
