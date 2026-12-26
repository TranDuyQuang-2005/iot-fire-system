# Chia train, validation và test

UCI 357 giữ các phiên gốc và ngày ghi theo thứ tự. Dùng validation ở phần cuối phiên training hoặc nhóm thời gian riêng, giữ hai phiên test theo thiết kế đã công bố; báo điều kiện phòng/door khác nhau. UCI 224 dùng forward chaining theo batch thời gian, không shuffle dòng, giữ batch cuối trước khi chọn feature. Twin gom trace theo scenario family, không để replay tương đương ở hai phía biên.

AN_TAM_REAL ưu tiên chia theo thiết bị và incident. Với một ESP32, báo holdout theo thời gian/sự cố trong phạm vi một bo, và ghi thiếu device-level external validation. Purge các cửa sổ khi history hoặc prediction horizon cắt ranh giới split. Chỉ tập train fit scaler, imputer; validation dùng chọn ngưỡng; giữ test thật và test mô phỏng riêng.

Chưa có split cháy độc lập để chạy đánh giá. Đóng băng manifest split, hash và nhãn trước Phase 2B.

Với SB112, group theo deployment và ngày/lượt kích thích khi xác định được. Không chia các workbook cảm biến của một sự kiện vào nhiều tập. Không gắn nhãn theo ngày hay theo cột cường độ tự đo. Với Mendeley V1, group theo scenario và lần lặp, giữ cả bốn node của một lần trong cùng split và tách nhóm nuisance nếu nguồn hỗ trợ.
