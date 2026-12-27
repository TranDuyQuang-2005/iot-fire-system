# Đối chiếu Firmware và Digital Twin

Kịch bản 6 giây dùng cùng input nhiệt độ và native binary: một đường gọi host trực tiếp, đường còn lại qua Twin/JSON. So sánh tuple timestamp, state trước/sau và object output quạt, bơm, còi, LED. Bốn mẫu khớp cả tuple, chênh thời điểm logic 0 ms ở mẫu đã so. NORMAL→HOT và HOT→NORMAL đều có trong trace.

Adapter dùng production state machine nên phép so này xác minh chuyển đổi input/output và timeline. Các kịch bản khác kiểm từng nhóm trạng thái, chưa bao phủ mọi nhánh baseline. T034 đến từ recovery fence. Nhãn có thể trống với state giữ nguyên hoặc predicate chưa đủ; guard và message nguồn vẫn giữ trong trace.

OLED, relay/contact, ADC, sai số cảm biến, jitter Wi-Fi, NVS flash và FCM nằm ngoài phép so. `pauseEnvironmentalSampling` tái hiện ngừng giao mẫu; `stuck` tái hiện input không đổi.
