# Bất biến Rule V3 và advisory

Kiểm từ RULE_BASELINE_V3.json và source đã giữ 141 rule, 33 điều kiện chuyển trạng thái, bảy state, ngưỡng làm mát 32/30 °C, cutoff bơm 30 giây, RESET và các đường an toàn gốc.

Hàm sidecar chỉ chứa trường advisory và bản trace control ban đầu. Với frame mismatch, test sẽ fail. Hash toàn bộ trace xác minh state, Fan, Pump, Buzzer, flags và guard nội bộ. Trên 50 frame thừa kế và ba payload advisory, tất cả 150 kết hợp giữ nguyên frame. Ca riêng dùng 9 frame (pause DHT/WAN) khớp qua hai lượt host. Không đưa điểm AI vào firmware, middleware hoặc command. Baseline cũ đã kiểm cutoff trong điều kiện Flame còn và RESET stale/local verification ở host. Phase 8 kiểm sự tách biệt của adapter mới với đúng các trace này, không coi như chứng cứ mới thay thế nghiệm thu phần cứng.
