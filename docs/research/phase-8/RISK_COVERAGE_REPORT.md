# Risk–coverage và recovery

Risk là lỗi trong các quyết định được chấm, mẫu số chỉ gồm các lượt có score. Recall chính tính cả fire abstain trong mẫu số dương. Bảng benchmark tách FN có quyết định, fire UNKNOWN và nuisance UNKNOWN. Với coverage 0%, risk không xác định.

| Hybrid Phase 8 | Biên score | Được chấm | Lỗi trong phần chấm | Fire UNKNOWN |
|---|---:|---:|---:|---:|
| Sạch | 0,00 | 7/7 | 1/7 | 0 |
| Sạch | 0,30 | 6/7 | 1/6 | 0 |
| Trễ/đảo thứ tự | 0,00 | 7/7 | 1/7 | 0 |
| Trễ/đảo thứ tự | 0,20 | 5/7 | 0/5 | 0 |
| Mất gói theo cụm | 0,00 | 0/7 | — | 4 |

Quét biên làm minh họa đường cong sau khi điểm đã khóa. Biên 0,20 ở trễ chưa có căn cứ chọn làm ngưỡng triển khai. Ở clean tăng biên đến 0,30 làm giảm coverage mà vẫn giữ lỗi. Mẫu quá ít để xác nhận calibration hoặc risk giới hạn.

Recovery được tính từ mốc kết thúc fixture đã công bố cho đến tick thứ hai có score liên tiếp. Với Hybrid, mất gói theo cụm và trễ/đảo thứ tự đều có 7/7 trace đạt điều kiện sau 10 giây theo mốc tương ứng. Kịch bản kết hợp dùng mốc kết thúc sát biên theo dõi +300 giây nên số liệu recovery bị giới hạn cửa sổ. Khi xét chẩn đoán deadline, cả bảy lượt ở kịch bản kết hợp vẫn UNKNOWN. [Benchmark](ROBUSTNESS_BENCHMARK.csv)
