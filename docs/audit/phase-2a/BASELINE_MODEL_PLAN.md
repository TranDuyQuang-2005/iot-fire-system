# Baseline và ứng viên mô hình

| Task | Baseline | Ứng viên và điều kiện |
|---|---|---|
| Forecast | Rule Engine V3, majority, persistence/naive | Logistic Regression để giải thích, Decision Tree và Random Forest, Gradient Boosting cho feature bảng. LSTM/GRU/Temporal CNN chỉ khi có nhiều chuỗi độc lập và nhãn onset. |
| Anomaly | Rolling median/MAD, naive no-alert | Isolation Forest hoặc mô hình chuỗi sau khi đủ bối cảnh normal/shift; ngưỡng từ validation. |
| Sensor fault | Quy tắc stuck/missing/stale có sẵn và residual đơn giản | Logistic/Tree/Boosting khi có defect label độc lập, train trên batch/hệ thiết bị phù hợp. |

So cùng dữ liệu, cùng đơn vị, cùng split, cùng cách tạo cửa sổ. Hạch toán PR-AUC, false alarms/giờ, CPU/RAM và latency. Disclose uncertainty theo nguồn và điều kiện. Chưa chọn hoặc fit model.
