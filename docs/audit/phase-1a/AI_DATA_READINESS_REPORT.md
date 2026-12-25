# Dữ liệu sẵn sàng cho nghiên cứu AI/ML

Trace gắn `SIMULATED`, ID giả lập, timestamp logic, firmware fingerprint, before/after, mode, rule ID khi xác định, cảm biến, chất lượng DHT, guard, timer, cờ output và wire payload. Telemetry wire có boot ID/epoch, sequence và thời điểm nguồn. Event wire có occurrence và sent time khi có clock.

Giữ missing/invalid khác số 0. Ghi duplicate và stale theo (device,boot,sequence) hoặc (device,sourceEventId) và receive timestamp. CSV lưu object JSON của sensor/guard/output. Lưu version, đơn vị, reason và nguồn label. Nhãn rule trích từ hành vi firmware, cờ output chưa có xác nhận vật lý.

Khi có dữ liệu thật được cho phép, đưa vào luồng `REAL_DEVICE` riêng kèm provenance, nguồn clock, chất lượng, incident ID và quan sát thực địa. Tách tập theo thiết bị/sự cố/thời gian trước khi làm dự báo và phát hiện bất thường. Phase 1A chưa huấn luyện hay đưa mô hình vào điều khiển.
