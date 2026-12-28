# Chọn cấu hình trên NIST

G1–G2 fit 36 lượt. G3 gồm 18 lượt dùng calibration. G4 gồm 18 lượt dùng chọn cấu hình và ngưỡng, tuyệt đối không fit trên FR4019. V5 gốc trên EN‑54 giữ vai trò cấu hình đăng ký của Phase 4.

Lựa chọn theo chi phí `3×FN + FP + 0,5×UNKNOWN`. Trọng số sạch 0,5 và bốn lỗi mỗi lỗi 0,125. Với điểm bằng nhau, ưu tiên ít miss/false alert/UNKNOWN theo thứ tự đã khóa, rồi thứ tự cấu hình cố định và ngưỡng. Phiên chọn hoàn tất với **calibrated temporal**, ngưỡng **0,35**, sàn confidence score toàn cảnh 0, chi phí 10,625. Gate đủ kênh và đủ dữ liệu vẫn hoạt động.

| G4, cùng protocol | F1 sạch | FP | FN | F1 lỗi phối hợp |
|---|---:|---:|---:|---:|
| Thermal proxy | 0,545 | 2 | 3 | 0,250 |
| Thermal RF | 0,571 | 9 | 0 | 0,500 |
| Đối chứng kiểu V5 | 0,632 | 7 | 0 | 0,455 |
| Phase 5 | 0,667 | 6 | 0 | 0,455 |

G4 là validation và kết quả trên tập đó mang thiên lệch lựa chọn. Không dùng chênh lệch G4 để thay kết quả độc lập. Cấu hình được khóa một lần, không mở rộng lưới sau khi chấm. [Manifest](INDEPENDENT_TEST_MANIFEST.json)
