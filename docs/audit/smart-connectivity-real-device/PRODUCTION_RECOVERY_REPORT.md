# Khôi phục sau cửa sổ bảo trì

1. Xác nhận A và B còn trong ba hồ sơ Wi‑Fi đã đọc. Android giữ hồ sơ A và B theo quyết định chủ thiết bị.
2. Tắt riêng Windows Hotspot B và trả Band về Auto. Ghi nhận Off và không còn client của hotspot.
3. Quan sát MQTT nối lại, Worker phát telemetry và Online. Chủ thiết bị xác nhận nhãn Gần nhất nằm trên mạng gốc A.
4. Kết thúc phiên BLE đã xác thực, Android quay lại màn hình quét trước khi tiếp tục nghiệm thu điện thoại.
5. Trả Wi-Fi và dữ liệu di động trên Android về trạng thái ban đầu. Chủ thiết bị đăng nhập lại, Dashboard báo Đã kết nối. Web production, Worker, Supabase và EMQX đều được kiểm lại.

Không reset/flash ESP32, không xóa hồ sơ Wi-Fi hoặc NVS, không sửa router và không deploy cloud. Trong thử nghiệm mạng có một gián đoạn có kiểm soát đã phục hồi. Hồ sơ B lưu trên bo nhưng hotspot thử B đã tắt.
