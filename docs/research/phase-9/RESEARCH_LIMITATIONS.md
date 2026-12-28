# Giới hạn và threats to validity

- Một ESP32 production và không có bench đo tải được xác nhận hiện tại. USB chỉ nhận dạng CP210x. Host và virtual trace không cung cấp bằng chứng mức relay khi reset, jitter vật lý, wear hoặc fault-tolerance của board ở điều kiện biên.
- Nhãn V4 yếu và ba frame thuộc một lượt thử khí. Cảm biến rail cần đối chiếu độc lập chứ không suy hỏng hoặc nồng độ.
- Mendeley một phòng và bảy lượt test. Phase 8 dùng lại test đã mở để thăm dò. Không suy quần thể fire thực tế, rate báo động theo giờ hoặc onset.
- Đồng hồ, vị trí đo và modality khác nhau giữa EN54, NIST, Mendeley và An Tâm. Phân lớp UCI là nhiệm vụ khí khác endpoint.
- Fault, transport budgets, số thiết bị và nguồn nhãn lab phụ thuộc kịch bản; chấm theo run và cùng deadline. Hiệu quả thay đổi dưới domain shift.
- FCM HTTP/API latency và quan sát NotificationRecord có độ phân giải khác. Kết quả thông báo trực tiếp trên một điện thoại không đồng nghĩa với production alert fanout hay toàn bộ hành vi Android.
- Phase 9 thu bằng chứng hiện thời theo cửa sổ hữu hạn. Không dùng một phiên online để khẳng định SLA, watchdog dài hạn hoặc tenant isolation production.
