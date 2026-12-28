# Khả năng kiểm định chuyển miền

| So với Mendeley | Có thể đối chiếu | Quyết định Phase 7 |
|---|---|---|
| AN_TAM_REAL_V4 | Nhiệt °C và RH %, có khác vị trí đầu đo và calibration | Có thể replay T/RH trên Twin. Thiếu ground truth cháy và negative exposure để chấm transfer sang An Tâm. |
| NIST TN1947 | T/RH có chung đơn vị | Giao thức Phase 5 dùng nền đầu run và clock thu, khác nền trước thí nghiệm của Phase 7. Giữ kết quả Phase 5. |
| FR4019 | Workbook Instruments có T °C và RH % | Xác minh lại checksum tám workbook. Sáu thiếu toàn bộ nền từ −180 đến −70 giây tương đối với thao tác tham chiếu, một có ba bin 10 giây và một nuisance có đủ. Không đủ cohort hai lớp cho model nhiệt đã khóa của Phase 7. |
| EN‑54 | Một số kênh liên quan khí và cháy | Dữ liệu nguồn nghiên cứu trước giữ unit/clock riêng và các phép thử cũ. Các nhóm CO, PM, UV đầy đủ chưa có ánh xạ đã kiểm. |
| UCI 309 và UCI 270 | Dữ liệu MOX có protocol khí | Đầu vào native và endpoint khác. Tránh chuyển MOX, CO ppm, PM và MQ‑2 ADC sang chung đơn vị. |

Không có điểm chuyển miền mới nào đi kèm các kiểm tra trên. Cần dữ liệu nguồn có clock và cửa sổ nền cùng định nghĩa, bố trí đo phù hợp và target độc lập. Kiểm tra thời gian FR4019 chỉ đọc cột clock và đối chiếu header, không fit lại và không chấm lại kết quả Phase 5. [Protocol Phase 5](../phase-5/INDEPENDENT_VALIDATION_REPORT.md)
