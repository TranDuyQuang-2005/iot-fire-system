# Đóng góp và kiểm tra giả thuyết

| Giả thuyết | Kết quả được hỗ trợ |
|---|---|
| Fallback dưới thiếu một số nhóm giữ coverage ở bộ dữ liệu có đồng hồ phù hợp | Có trên Large Scale 3 dưới fault fixture phối hợp. V5 đạt coverage 100%, V4 và gate toàn cục 0%. |
| Hybrid vừa giữ toàn bộ khả năng phát hiện vừa giảm báo nhầm so với RF | Chưa có bằng chứng ổn định. Trên sạch, V5 giảm FP nhưng tăng FN so với RF; V6 giữ FN và giảm FP trên 20 lượt. |
| Giữ chỗ bảo vệ dữ liệu nghiêm trọng ở cùng mức dung lượng | Có trong workload đã mô phỏng. Chi phí là tổng số bản ghi mất và đuôi latency cao hơn trong kịch bản 40 slot. |
| Bảo toàn nhiều gói làm chất lượng tư vấn luôn tốt hơn | Chưa được hỗ trợ. FIFO giúp V5 trong các phép thử tích hợp ở đây. Thứ tự, độ mới và nội dung các gói còn lại cũng ảnh hưởng kết quả. |
| Twin mở rộng guard và giữ độc lập đường tư vấn | Có qua trace C++ và đối chiếu ba dạng tư vấn theo từng frame. Không suy rộng sang phần cứng. |

Giá trị nghiên cứu là phép so ghép giữa dữ liệu nhận và chất lượng advisory trên cùng các lượt đã khóa, kèm một track Twin V3 độc lập để kiểm ranh giới an toàn. Kết quả phục vụ phương pháp và thiết kế nghiệm thu tiếp theo. Không có căn cứ tuyên bố ưu tiên trên toàn bộ lĩnh vực.
