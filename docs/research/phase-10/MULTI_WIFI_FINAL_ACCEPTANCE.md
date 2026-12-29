# Nghiệm thu Multi-WiFi

Kế thừa A → B → A và MQTT reconnect trong ma trận Phase 9. B được chủ thiết bị chọn làm dự phòng và mạng cũ làm ưu tiên. Firmware hiện tại chọn mạng recent trước rồi xét priority số lớn trước. Ứng viên đổi sang priority số lớn trước, recent chỉ dùng để phân giải đồng mức. Bộ nhớ có tối đa năm profile. Nạp lại cùng SSID cập nhật profile hiện có, kết nối mới chỉ commit sau IP generation mới hợp lệ.

| Tiêu chí | Bằng chứng |
|---|---|
| Đổi A/B, dự phòng và MQTT reconnect | INHERITED_PASS, không lặp lại cùng giao thức khi không cần |
| Thứ tự, profile trùng và sức chứa | Kiểm ở mã và fixture kế thừa, chưa xác nhận full-limit production |
| Mật khẩu sai, AP vắng, rollback | Nguồn cho thấy timeout 15 s và retry profile cũ. Ca phá kết nối trên bo cần cửa sổ bảo trì riêng. |
| Chỉnh và xóa | Giữ hồ sơ gốc và B. Nghiệm thu xóa bằng profile thử cô lập. |
| Mạng ưu tiên lâu dài | Xem [lượt chuyển mạng](LONG_TERM_WIFI_RECOVERY_REPORT.md) |

[Matrix Phase 9](../phase-9/MASTER_ACCEPTANCE_MATRIX.csv) · [Thông tin lưu profile](../../smart-connectivity-release/NVS_STORAGE_DESIGN.md)

## Phát hành An Tâm 1.3.1

Host test đối chiếu priority, tie, fallback và ghi đè hồ sơ trùng PASS. Priority kiểu số lớn được thử trước. Kết quả nối A và chuyển dự phòng B trên firmware release A = 9, B = 4 theo xác nhận của chủ. Chủ tự kiểm thử mất mạng, fallback tự động và MQTT phục hồi, PASS_OWNER_CONFIRMED. Ca tắt AP A tại chỗ có đo và thử có kiểm soát vẫn BLOCKED vì không có quyền quản trị A..
