# Giả thuyết nghiên cứu

| Mã | Giả thuyết | Kết quả trong phạm vi thử |
|---|---|---|
| H1 | Hybrid cải thiện F1 và báo nhầm so với proxy và mô hình AI mạnh nhất dưới cùng horizon. | Chỉ được hỗ trợ một phần so với proxy trên dữ liệu sạch 120 giây. Random Forest có F1 cao hơn và ít báo nhầm hơn các Hybrid đã thử. |
| H2 | Kiểm tra tin cậy giúp nhận diện dữ liệu không phù hợp và giữ đủ bao phủ. | Phần nhận diện được quan sát. Coverage mất hoàn toàn khi lỗi phối hợp ở cấu hình hiện tại. |
| H3 | Dùng chung logic giảm bất nhất trong adapter và khi chạy trực tiếp. | Hai đường chạy trùng khớp 73/73 frame ghép được. Mức cải thiện so với một Twin viết độc lập chưa được đo. |
| H4 | Durable và idempotency giảm mất/trùng với chi phí lưu đệm và chờ. | Được hỗ trợ trong harness cho disconnect và lost ACK. Queue đầy vẫn gây mất. |
| H5 | Tư vấn ngoại tuyến có thể quan sát cùng V3 mà vẫn giữ nguyên trace quyết định. | 14/14 frame trong một kịch bản. |
