# Ablation và độ bền

Giữ nguyên model và ngưỡng, áp dụng ablation có khai báo trước trên tập test. Không coi số channel count tự nó tương đương với số tín hiệu độc lập.

| Điều kiện | Hybrid V5, phát hiện fire / coverage | Hybrid temporal, phát hiện fire / coverage |
|---|---:|---:|
| Đủ cảm biến | 4/4, 100% | 4/4, 100% |
| Bỏ PM | 2/4, 100% | 2/4, 100% |
| Bỏ CO, CO₂, H₂ | 4/4, 100% | 4/4, 100% |
| Bỏ UV | 4/4, 100% | 4/4, 100% |
| Bỏ VOC raw | 3/4, 100% | 3/4, 100% |
| Bỏ hai node gần 0008/0009 | 3/4, 100% | 3/4, 100% |
| Chỉ node xa 0012 | 2/4, 100% | 0/4 có quyết định, 0% |
| Mất toàn bộ cảm biến | 0/4 có quyết định, 0% | 0/4 có quyết định, 0% |

PM có đóng góp lớn nhất trong các ablation một nhóm đã thử. Nhiệt/ẩm đơn lẻ cho F1 0,667. Bỏ temporal smoothing nhưng giữ reliability cho cùng kết quả endpoint sạch và kết quả còn phụ thuộc fault. Một node xa làm Hybrid temporal abstain vì quy tắc yêu cầu hỗ trợ từ nhiều node cho độ tin cậy. Coverage giảm phản ánh chính sách của model, đồng thời làm mất khả năng phát cảnh báo tại mốc đó.

Ở phép thử giao thông, loại 441 bản sao retransmission cho quyết định giống hoàn toàn clean. Mất gói theo cụm hoặc trễ/đảo thứ tự cho 0% coverage tại +120 giây vì packet đến muộn hoặc đã quá cũ. Với lỗi phối hợp, Hybrid temporal vẫn ghi nhận cả bốn fire nếu đợi trong khoảng 300 giây, song có một nuisance phát sinh ALERT liên tiếp. Đánh giá theo deadline và theo trace rộng hơn cần cả hai vì độ trễ khác nhau. Không gộp tất cả UNKNOWN vào TN.

[Metrics theo fault và ablation](MODEL_BENCHMARK.csv)
