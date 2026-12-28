# Câu hỏi nghiên cứu cuối

| RQ | Câu hỏi kiểm chứng | Đơn vị bằng chứng và kết luận |
|---|---|---|
| RQ1 Digital Twin | Dùng chung logic firmware có tăng khả năng tái lập kiểm chứng và giảm sai lệch không? | Trace C++ và guard tái lập, các ca mới xác minh host cutoff/RESET. Chưa có so sánh thực nghiệm với Twin viết độc lập hoặc parity vật lý ngoài NORMAL. |
| RQ2 Fault tolerance | Cơ chế bảo toàn sự kiện ảnh hưởng ra sao đến chất lượng dự báo và độ bền? | So cùng run và cùng workload khi thay policy. Ít mất nghiêm trọng hơn trong một số kịch bản nhưng có trade-off. Thêm gói không tạo F1 cao hơn trên FR4019. |
| RQ3 Hybrid AI | Độ tin cậy theo kênh cải thiện cân bằng coverage, báo nhầm và bỏ sót trong các miền hay không? | Hỗ trợ khả năng giữ coverage ở nhiều lỗi, nhưng ưu thế về FP/FN không được hỗ trợ trên chuyển nguồn. Kiểm chứng early warning thiếu onset. |
