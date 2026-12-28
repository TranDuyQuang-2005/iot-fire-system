# Độ tin cậy kênh

Cổng chất lượng dùng số mẫu nền, số quan sát gần, tuổi mẫu, số node hỗ trợ, miền giá trị và cờ lỗi. Không dùng dữ liệu sau deadline hoặc hỗ trợ từ một modality để kết luận đủ thông tin cho mô hình full. Ở lab, clock skew mô phỏng dịch 30 giây so với tham chiếu sequence và làm 7/7 UNKNOWN ở mốc chấm, phù hợp policy loại timestamp không nhất quán. Đây là cấu hình có clock tham chiếu, không suy rằng đồng bộ thực địa đã đạt.

Mất ngẫu nhiên và đảo thứ tự có 100% coverage đối với Hybrid trong fixture Phase 8 và 4/4 fire, 1/3 nuisance báo động. Mất toàn bộ kênh cho 0% coverage. Cờ saturation mô phỏng loại CO và PM05 trong interval, cùng giữ các kênh nguồn còn lại. Hybrid phát hiện 4/4 fire, 0/3 nuisance trong fixture đó. Kết quả không chứng minh tự chẩn đoán rail, vì lỗi thật có thể không đi kèm cờ metadata.

Kênh native MQ-2 có rail cao phổ biến. Kết quả stuck-high không cờ cho 0/3 WARNING đồng thuận dù phần lớn frame có thể thẩm định. Tách rõ coverage đầu vào, điều kiện đánh giá và thông tin về hiện tượng cần phát hiện. [Native](AN_TAM_NATIVE_MODEL_REPORT.md)
