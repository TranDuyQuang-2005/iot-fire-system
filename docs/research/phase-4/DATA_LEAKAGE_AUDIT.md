# Kiểm tra rò rỉ Phase 4

- Hai giai đoạn `freeze` và `evaluate` dùng cùng bộ xác minh checksum. `freeze` đọc CSV Large Scale 1–2. Mã khóa trước commit `a789112`, manifest được ghi vào commit `808f30d` trước khi mở CSV hai cohort để chấm. Bản khóa giữ SHA‑256 dữ liệu, code, weights, ngưỡng và protocol. `EVALUATION_STARTED.json` ngăn chấm lại trong cùng thư mục.
- Các nhóm fit, calibration và chọn ngưỡng tách biệt. Large Scale 1 fit, Large Scale 2 chia theo lớp sau khi loại bốn prefix trùng. Bản ghi từ clock reset sau đoạn đầu không được chiếu vào cửa sổ đã qua. Feature loại tên run, loại thí nghiệm, ngày, nhãn và tên campaign.
- Chữ ký SHA‑256 của 61 bin đầu phát hiện bản trùng đủ dữ liệu. Trong Large Scale 3, ba lượt cùng prefix mà nhãn không nhất quán được loại khỏi tập chính theo quy tắc đã khóa. Bảng nominal ghi đủ cả 23 để đánh giá độ nhạy. Chưa đánh giá trùng gần đúng và sự phụ thuộc giữa các lần thử tại cùng phòng.
- G5 đã mở ở Phase trước và giữ ngoài Phase 4. Sự cố đơn vị Small Scale được ghi sau khi chạy khóa. Không thay cách đọc hoặc lựa chọn mô hình theo kết quả này.
- Bootstrap chạy theo lượt với phân tầng fire/nuisance trong từng cohort. Khoảng 95% chỉ phản ánh biến động mẫu trong cohort, không bao quát biến động giữa site.
