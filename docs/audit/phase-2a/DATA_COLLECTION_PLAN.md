# Kế hoạch thu thập và phân tầng dữ liệu

| Tầng | Quy trình |
|---|---|
| PUBLIC_REAL | Kiểm provenance, quyền, đơn vị và định danh phiên; tải URL allowlist. Raw ZIP giữ nguyên và được hash. |
| AN_TAM_REAL | Chờ phê duyệt ghi dữ liệu. Thu môi trường bình thường và trace bench an toàn từ ESP32. ID bút danh. Ghi firmware, clock, sai số, thiết bị/cảm biến, trạng thái mẫu/chất lượng và nhật ký người xác nhận. |
| SIMULATED | Chạy kịch bản xác định hoặc lưu seed nếu bổ sung randomness. Lưu input, version firmware/rule, fingerprint, scenario family, giả định, logic timestamp và cờ output. |

Raw lưu riêng theo nguồn. Parser chuẩn hóa schema v1 và thống kê kiểm tra. Tách canonical, dữ liệu bị loại/quarantine và dataset dùng cho từng task. Giữ nhận dạng nguồn khi join hoặc xuất. Không nội suy nhiệt, gas, flame hoặc timestamp ở tầng canonical. Dữ liệu thật và consent cần quy trình lưu trữ có kiểm soát trước khi chia sẻ.
