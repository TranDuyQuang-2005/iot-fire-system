# Đóng góp kỹ thuật và bằng chứng

- Giữ cùng C++ quyết định trong firmware và Twin, bổ sung replay cặp, kiểm tra tái lập và ma trận phân biệt cạnh có hướng với điều kiện chuyển. Bằng chứng đã có cho 14 cạnh và 73 frame so trực tiếp.
- Đo riêng giao nhận, ghi idempotent, ACK và thứ tự dựa trên watermark bằng workload có đối chứng. Kết quả làm rõ chi phí chờ và giới hạn khi queue đầy ở cấp mô phỏng.
- Đưa coverage và lỗi bỏ lượt vào ablation Hybrid. Gate ngăn phát điểm tư vấn khi dữ liệu không đủ, nhưng coverage bằng 0 dưới lỗi phối hợp đặt giới hạn rõ ràng cho cấu hình được thử.
- Ghép tín hiệu chất lượng, trace firmware và advisory trong phép chạy ngoại tuyến có thể tái lập. Giữ lớp cảnh báo an toàn bên V3 là thiết kế kỹ thuật, được kiểm tra trên một trace và kiểm thử biên.

Các đóng góp được phát biểu ở phạm vi dự án và harness. Khẳng định ưu tiên học thuật, lợi ích hiện trường, hiệu quả sớm và khả năng tổng quát hóa cần nghiên cứu đối chứng độc lập.
