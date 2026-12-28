# Profile tài nguyên host

| Phép đo | P50 | P95 | P99 |
|---|---:|---:|---:|
| Feature causal full, ms/cửa sổ | 7,071 | 7,201 | 7,205 |
| Scoring ba candidate, ms/cửa sổ | 0,170 | 0,189 | 0,192 |
| Native detector trên fixture, ms/frame | 0,033 | 0,035 | 0,035 |

Dòng full đo bình quân mỗi cửa sổ trong batch 55 cửa sổ, năm phép lặp. CPU trung bình cho feature + score 7,22 ms/cửa sổ. RSS tiến trình khoảng 201 MB, peak working set 286,6 MB, peak allocation Python riêng khi score khoảng 112 KB. Pickle hai mô hình và ngưỡng dài 3.418 byte. Bench Native dùng fixture 2.000 frame, 10 lượt, CPU trung bình 0,031 ms/frame và peak allocation 5,3 KB. Percentile là của các trung bình batch, không phải p99 packet hoặc inference đơn lẻ ngoài tính năng.

Phase 8 full giữ 120 giây trailing và 110 giây khoảng nền riêng theo trial. Giới hạn Native 90 giây, tối đa 96 mẫu; frame model ở nhịp 10 giây, native xử lý theo receipt. Các thông số chưa định lượng CPU, flash hoặc RAM trên ESP32, nhất là khi BLE và MQTT hoạt động đồng thời. [Vị trí vận hành](EDGE_VS_BACKEND_EVALUATION.md)
