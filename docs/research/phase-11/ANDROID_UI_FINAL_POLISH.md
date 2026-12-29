# Vùng hiển thị Android 1.3.2

Ở 1.3.1, nội dung Cài đặt kết nối cuộn theo viewport WebView toàn màn hình. Padding ở đầu nội dung trôi khỏi màn hình, để thẻ đi qua vùng thanh trạng thái trong suốt. Ở 1.3.2, host Android giữ phần đệm inset trên/dưới bên ngoài vùng cuộn. Khu vực cuộn riêng dùng chiều cao viewport động và có khoảng cuộn quanh các trường nhập. Dashboard Android giữ dải màu của theme dưới thanh trạng thái khi cuộn. Liên kết dạng nút dùng màu accent để tránh màu visited của WebView.

| Ca thử | Kết quả | Bằng chứng |
|---|---|---|
| Cuộn Wi-Fi trên 1.3.1 và 1.3.2 | PASS_REAL, nội dung nằm dưới thanh trạng thái và trên thanh điều hướng | android-wifi-before.png, android-wifi-after.png |
| Cuộn Biểu đồ và chuyển tab | PASS_REAL, không chồng biểu tượng thanh trạng thái | android-charts-scroll-after.png |
| Xác thực OLED và mở bàn phím | PASS_REAL, trường nhập và nút Hủy vẫn thấy được, trường để trống | android-wifi-keyboard.png |
| Hộp chọn chỉ số và bảng cài đặt | PASS_REAL, mở/chọn/đóng trên máy Android | android-index-menu.png, android-theme-restored.png |
| Sáng, tối, theo hệ thống | PASS_REAL, kiểm tra trên APK. Khôi phục Theo hệ thống và tiếng Việt | android-charts-light-en.png, android-theme-restored.png |
| Web và inset mô phỏng với kích thước khác | Hồi quy cục bộ đạt trên bản Angular build | insets-regression.log |

Hotspot, Wi-Fi profiles và mã OLED không xuất hiện trong log chia sẻ. Lượt UI dừng trước nhập mã. Các ca BLE offline và SoftAP lưu hồ sơ lấy bằng chứng Phase 10. Thay đổi CSS/host giới hạn Android. [Phát hành](PRODUCTION_RELEASE_REPORT.md)
