> Hồ sơ kế thừa từ checkpoint 599765c. Luồng tự mở phiên, Android 1.3.0 và kết quả mới được ghi trong [báo cáo provisioning](AUTOMATIC_PROVISIONING_REPORT.md) và [ma trận nghiệm thu](WIFI_BLE_ACCEPTANCE_REPORT.md).

# Ma trận Wi-Fi

| Ca | Kết quả |
| --- | --- |
| WIFI-01 | Chưa thử reboot bo. Host kiểm chọn hồ sơ gần nhất. |
| WIFI-02–05 | Chưa chạy SoftAP, nhập mật khẩu đúng/sai hoặc AP thật. |
| WIFI-06 | Host đạt thử thứ tự failover. Chuyển RF thật chưa thực hiện. |
| WIFI-07–11 | Chưa thử hotspot, mất mạng, reboot hoặc cắt nguồn khi đang lưu. |
| WIFI-12 | Host PASS giới hạn 5 hồ sơ, giữ nội dung cũ khi thêm hồ sơ thứ sáu. |
| WIFI-13–14 | Host PASS xóa, chỉnh hồ sơ và sắp xếp. NVS thật chưa kiểm. |
| WIFI-15–16 | Chưa thử có Wi-Fi nhưng mất Internet hoặc broker. |
| WIFI-17–18 | Có timeout phiên và kiểm quyền trong mã. Chưa thử trên bo. |
| WIFI-19 | Rà đường log/API không trả mật khẩu. Chưa thực hiện xác minh UART/log runtime. |
| WIFI-20 | Diff các tệp rule và durable store khớp checkpoint. Chưa có bằng chứng vật lý bảo toàn NVS khi cắt nguồn. |

MSVC host test cũng xác minh dữ liệu phiên bản lỗi, hồ sơ trùng và millis rollover. Kết quả console trong evidence.
