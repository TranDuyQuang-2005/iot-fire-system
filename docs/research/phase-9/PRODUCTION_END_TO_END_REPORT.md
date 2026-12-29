# Production end-to-end Phase 9

Bảng dưới đây ghi kết quả của đợt nghiệm thu Phase 9 ban đầu. **Cập nhật 29/12/2026.** ESP32 mất kết nối ở đầu đợt kiểm, sau đó tự nối lại qua Wi-Fi B khi bật hotspot Windows 2,4 GHz. EMQX có phiên, Supabase nhận dữ liệu mới và Android hiện «Đã kết nối». B đang bật tạm theo xác nhận của chủ thiết bị. [Kiểm tra ngày 29/12/2026](PRODUCTION_RECHECK_2026-12-29.md)

| Lớp | Kết quả hiện thời |
|---|---|
| EMQX | Management GET 200, một phiên khớp ESP32_001, connected. Counter nhận tăng trong probe. Máy laptop xác minh chứng thư/hostname endpoint TLS 1.3 cổng 8883; cấu hình MQTT/TLS của board kế thừa. |
| Cloudflare Worker | Health 200. REST 401 khi thiếu phiên, CORS xác minh với Hosting. Cookie/token đăng nhập hợp lệ do chủ dự án nhập trực tiếp trên Web. |
| Webhook | Telemetry/event/command-response trả 401 khi thiếu xác thực và 400 với JSON null hợp lệ về cú pháp có auth. Không tạo event, command hoặc bản ghi. Live data vẫn tăng qua luồng thiết bị. |
| Supabase | GET 200 theo khóa thiết bị tra từ DeviceCode, hàng mới xuất hiện giữa hai lần đọc. Mẫu mới nhất trong một probe khoảng 1,7 giây theo Date HTTP. Ledger ASP.NET TelemetryWatermarks vẫn trả 403. |
| REST / realtime | Login, devices, latest và readings 200. WebSocket của trình duyệt nhận ba frame đúng device code, boot epoch 65, seq 41090–41092 tăng 1 mỗi frame, cách nhau xấp xỉ 2 giây. |
| Web Firebase / Android | Hosting login 200, asset main-XRZEWNOC.js SHA‑256 11593d6c2513d5b6ad49d35ea2f4c57baac29f187abe3cef87e99fdcf9e58e57. Web và Android badge Đã kết nối, Android báo Nhiệt độ cao; WS và DB quan sát HOT/MANUAL. |

WebSocket orderly tương thích với watermark Durable Object. Không gửi replay có chủ đích vào production. Dưới thiếu auth, route realtime trả 401. Latest và readings xác minh một tài khoản hợp lệ. Phân quyền staging đã kiểm Operator/Viewer, tenant scopes và dispatch. Source Worker live đứng trên môi trường một bộ, route đọc trong mã đang kiểm yêu cầu login rồi lọc device theo mã khi cần, chưa có phép đối chứng hai tenant chính thức. Ghi trạng thái tenant isolation production UNVERIFIED và không thực hiện test xuyên tài khoản ngoài phạm vi.

Health/asset là bằng chứng phiên bản phục vụ. Worker deployment ID của rollout được kế thừa, lần đọc quản lý qua credential cục bộ chưa đối chiếu được. Không quan sát một event nguồn mới đủ căn cứ kết luận ACK thực địa trong cửa sổ. Phase 9 không ép disconnect để tạo stale/offline. [Kết quả trước đó](../../audit/smart-connectivity-real-device/END_TO_END_REPORT.md) · [Rollback](../../smart-connectivity-release/PRODUCTION_CLOUD_DEPLOYED.md)
