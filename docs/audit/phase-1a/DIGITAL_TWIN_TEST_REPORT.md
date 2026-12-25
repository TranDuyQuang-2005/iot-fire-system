# Kiểm thử Digital Twin

| Kịch bản | Kết quả | Bằng chứng |
|---|---|---|
| Cooling, fire, cutoff, offline, reboot, RESET sai/đúng | Hai lần chạy cùng input bằng nhau; năm state, cutoff và recovery hold. | `evidence/incident.json` |
| Gas, tốc độ tăng, DHT lỗi | WARNING/HIGH_RISK/FIRE xuất hiện; invalid DHT được ghi. | `evidence/risk.json` |
| DHT cũ và tái cháy | Mẫu hợp lệ nhưng quá tuổi bị từ chối RESET; POST_FIRE trở lại FIRE. | `evidence/stale.json` |
| Host trực tiếp và adapter | Bốn cặp timestamp/state/output khớp. | `evidence/parity.json` |
| Định danh | Từ chối ID thiếu prefix SIM. | `evidence/TWIN_VERIFY.log` |

Replay NDJSON Phase 0B đã nhập thử bằng runner. Host và loopback Phase 0C bổ sung bằng chứng duplicate/late ACK, telemetry đến muộn và DB restart. Các kịch bản này chưa có so sánh vật lý.
