# Khôi phục Wi-Fi dài hạn

Chủ dự án chọn mạng cũ A là mạng ưu tiên và hotspot B 2,4 GHz là dự phòng. Điện thoại nhận mã OLED và cấu hình Wi-Fi tại chỗ trong cửa sổ có giám sát.

| Lượt | Dấu quan sát | Kết quả |
|---|---|---|
| Lượt đầu | Nút lưu lúc đầu bị vô hiệu hoá. Sau khi nút bật, thao tác diễn ra khoảng 663 giây sau probe mở BLE. Phase ứng dụng báo gián đoạn. | Phù hợp vượt giới hạn phiên 300 giây. Không có bằng chứng STA đã thử mạng A. |
| Lượt phiên mới | Chủ dự án xác nhận đã bấm lưu. ADB đọc «ESP32 chưa kết nối được. Kiểm tra mạng và mật khẩu». Trong 17 lần đọc tiếp theo, broker hiện một phiên và B có một client. ReceivedAt tiếp tục tiến. | A chưa xác minh. Triệu chứng thuộc nhánh kết nối thất bại, mã STA/IP chưa có. |
| Sau nghiệm thu | Hotspot B không bị tắt. Probe cuối kiểm lại EMQX, TLS, Supabase, Worker và Hosting. | Production tiếp tục qua đường dự phòng. |

Một profile mới chỉ được lưu sau khi có IP generation mới. Không tìm được bằng chứng xác nhận NVS chứa profile A cập nhật. Ưu tiên source cũ thử mạng gần nhất trước priority, nên B từng dùng có thể đứng trước A. Ứng viên đổi thứ tự: priority số lớn trước, recent dùng khi cùng priority. Ca host kiểm A cao hơn B, B dùng khi A đã thử, profile trùng giữ đúng số slot và tie-break. Sửa này không ép rời một phiên đang ổn định.

Để chuyển A, kiểm mạng 2,4 GHz khả dụng tại vị trí thiết bị, cấu hình WPA phù hợp, mật khẩu và DHCP qua phép đo an toàn. Xác minh MQTT, mẫu mới và B không còn client của ESP32 trong lượt chuyển thành công. B tiếp tục làm dự phòng khi bo đi nhiều nơi. [Bằng chứng đã lọc](evidence/PHASE10_SANITIZED_ACCEPTANCE.json)

## Phát hành An Tâm 1.3.1

Giữ hotspot B hoạt động trong cửa sổ phát hành. Nghiệm thu mạng A trước khi thử failover. Chủ dự án nhập thông tin mạng trực tiếp trên điện thoại. Việc ESP32 vận hành lâu dài bằng A và B chỉ làm dự phòng hiện A đang phục vụ production. Hotspot B giữ cấu hình 2,4 GHz, Windows đã tắt riêng bộ hẹn giờ tự ngắt khi không có máy khách để B sẵn sàng dự phòng..
