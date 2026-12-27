# Lịch sử nạp ESP32 và nghiệm thu production

Ngày kiểm tra 2026-12-27 UTC. Phạm vi kế thừa bắt đầu từ `54fbb63` trên nhánh `feature/an-tam-smart-connectivity`. Worktree chính tại `E:/iot-fire-system` làm nguồn tra Git. Checkpoint mới chỉ ghi nhận kết quả nghiệm thu trên nhánh tính năng.

## Lịch sử có bằng chứng

| Nguồn | Kết quả xác minh |
| --- | --- |
| Phase 0B `0738bb3` | Arduino CLI và PlatformIO compile firmware. Chưa nạp hoặc chạy trên ESP32 thật trong phase này. [Báo cáo build](../audit/phase-0b/FIRMWARE_PARITY_REPORT.md) |
| Phase 0C `7d2ddb8` và Phase 1B `4623c97` | Build và các kiểm tra host/staging tạo baseline dùng lại. HW‑03 yêu cầu đo cạnh GPIO và relay lúc reset, mất nguồn và khởi động. Phase 1B chưa ghi nhận phép đo này. [Kế hoạch phần cứng](../audit/phase-0c/HARDWARE_ACCEPTANCE_PLAN.md) · [Xác minh F02](../audit/phase-1b/F02_PHYSICAL_VERIFICATION.md) |
| Staging, `caa654aa`, 26/12/2026 | Hai thử lại trước lần ghi đầu không có xác nhận thành công. Log xác minh đã ghi ứng dụng PlatformIO 977.328 byte vào `app0` tại `0x10000`. Firmware này sau đó tái hiện Task Watchdog với `IDLE0` và reset. [Log nạp](../audit/hardware-acceptance/evidence/FLASH.log) · [Log tái hiện](../audit/hardware-acceptance/evidence/SERIAL_WATCHDOG_REPRO.log) |
| Staging, bản sửa watchdog, cùng checkpoint | Log thứ hai xác minh đã ghi image 977.840 byte vào cùng `app0`. Phiên Serial sau nạp ghi nhận `NORMAL/AUTO` và cờ bơm, quạt, còi `OFF`. Không quan sát watchdog trong cửa sổ theo dõi sau nạp. Có telemetry thật vào staging. [Log nạp](../audit/hardware-acceptance/evidence/WATCHDOG_FLASH.log) · [Serial sau nạp](../audit/hardware-acceptance/evidence/SERIAL_AFTER_WATCHDOG_FIX.log) · [Nghiệm thu ESP32](../audit/hardware-acceptance/ESP32_ACCEPTANCE_REPORT.md) |
| `An-Tam-ESP32-Android-Staging.zip` | Đối chiếu SHA‑256 từng mục của hai log nạp và hai báo cáo ESP32 với worktree `caa654aa`. Cả bốn mục trùng khớp. ZIP lưu bản sao cùng bằng chứng. |

Lần nạp staging sử dụng ESP32-D0WD-V3 rev. 3.1, flash 4 MiB và USB CP210x COM7. Firmware build bằng PlatformIO Core 6.2.0, platform `espressif32` 6.12.0 và Arduino core 2.0.17. Công cụ `flash_app.py` dùng esptool kiểm board, backup, partition, boot selector và đầu image trước khi ghi riêng app slot. Hai log nạp xác nhận kết quả qua công cụ này. Hồ sơ Arduino CLI tìm được ghi nhận compile và layout artifact. Rà Git, các worktree, log công cụ cục bộ và ZIP không tìm thấy một lần nạp thành công độc lập bằng Arduino CLI hay bằng một lệnh upload PlatformIO khác. [Báo cáo nạp staging](../audit/hardware-acceptance/FIRMWARE_FLASH_REPORT.md) · [Công cụ nạp có kiểm tra](../../tools/hardware-acceptance/flash_app.py)

## Điều kiện tải của các lần nạp

- **Bàn thử có xác nhận cách ly.** Hồ sơ staging xác nhận tải thật đã được cách ly khi vào ROM để nhận diện và sao lưu. Hai lần nạp trên thuộc cùng đợt staging. Log ghi flash không ghi riêng trạng thái cấp điện của từng tải ở mỗi lượt, cũng không có trace điện của relay hay còi xuyên suốt reset và nạp. Cờ `OFF` trong Serial là trạng thái ứng dụng sau boot. [Hồ sơ bàn thử](../audit/hardware-acceptance/ESP32_ACCEPTANCE_REPORT.md)
- **Nguyên bộ thiết bị.** Chủ thiết bị cho biết trước đây vẫn cập nhật qua USB khi thiết bị còn nguyên bộ. Chưa tìm được log đối chiếu cho một lần như vậy có xác nhận cả ba tải vẫn được cấp điện, tình trạng thực tế của tiếp điểm và còi từ lúc reset đến khi ứng dụng chạy. Việc để nguyên cụm lắp ráp tự nó chưa xác định nguồn tải lúc nạp.
- **Cấu hình hiện tại.** Pin map trong mã không đổi giữa `caa654aa` và `54fbb63` đối với bơm GPIO21, quạt GPIO25 và còi GPIO19. Windows hiện thấy CP210x COM7. Chưa có sơ đồ hoặc ảnh định danh đối chiếu được đường cấp nguồn, điều khiển relay và còi giữa bàn thử cũ và bộ hiện tại. Vì vậy chưa xác minh được cấu hình điện có đổi hay điều kiện cách ly cũ còn áp dụng. [Pin map](../../firmware/include/config.h) · [Hồ sơ an toàn](HARDWARE_SAFETY_VERIFICATION.md)

ESP32 mặc định tắt tầng xuất của ba GPIO trong và ngay sau reset. `setup()` mới cấu hình output và ghi mức tắt sau khi ứng dụng bắt đầu. Esptool dùng các tín hiệu DTR/RTS để vào ROM trên bo có mạch auto-reset. Nguồn và mạch kéo mức bên ngoài quyết định trạng thái thực của tải trong khoảng này. HW‑03 vẫn chưa có bằng chứng đo. [Espressif, bảng 8](https://documentation.espressif.com/esp-hardware-design-guidelines/en/latest/esp32/esp-hardware-design-guidelines-en-master-esp32.pdf#page=18) · [Espressif, auto-reset](https://docs.espressif.com/projects/esptool/en/latest/esp32/advanced-topics/boot-mode-selection.html#automatic-bootloader)

**Điều kiện đang chặn nạp.** Cần bằng chứng trên cấu hình hiện tại cho thấy cả bơm, quạt và còi được giữ ở trạng thái an toàn từ reset qua ROM, thao tác ghi và khởi động lại. Phương án ít can thiệp nhất là xác minh điểm ngắt nguồn tải hoặc khóa bảo trì sẵn có, thao tác được từ bên ngoài, bao phủ đủ ba tải trong khi USB chỉ cấp nguồn cho ESP32 và không cấp ngược về tải. Nếu dựa vào trạng thái mặc định của mạch tải, cần biết model relay, VCC/JD‑VCC và nguồn tải, sơ đồ IN1/IN2 và tiếp điểm COM/NO/NC, trạng thái mạch còi khi GPIO thả nổi, cùng bằng chứng áp dụng được khi reset. Chưa tìm thấy sơ đồ lắp thực tế hay cơ chế này trong hồ sơ đã tra. Không mở COM7, reset, phát lệnh tải hoặc nạp firmware trong phiên này.

## Artifact production và rollback

| Hạng mục | Kết quả phiên này |
| --- | --- |
| Candidate PlatformIO `ed5ffe0` | Giải mã DPAPI trong bộ nhớ. Hash file bảo vệ và image khớp manifest. Image 1.300.032 byte, SHA‑256 `8cc39923ab630a723a31402c72609608c36f8e79a087e70fce73dd618ffc26d1`. |
| Backup flash checkpoint | Giải mã và đọc đủ 4.194.304 byte trong bộ nhớ. SHA‑256 `cd6c2581d0dc68ebfb41db1920d09643dfb4608974aff0fea71e8c3f0f34651e` khớp. Sáu phân vùng trong bảng đều trùng manifest, gồm NVS, otadata và hai slot app. |
| Dung lượng app | Mỗi slot trong ảnh backup là 1.310.720 byte. Sau căn sector 4 KiB, image chiếm 1.302.528 byte và còn 8.192 byte. |
| Điều kiện ghi | Chưa đọc partition hay slot live và chưa tạo backup mới của bo. Trước khi ghi cần xác minh các mục này trên chính thiết bị sau khi đạt điều kiện tải. Chỉ ghi app slot đã xác minh, kiểm tra SHA‑256 đọc lại, giữ phân vùng, slot còn lại, metadata, NVS và dữ liệu Wi‑Fi, device ID, outbox. [Kế hoạch rollback](ROLLBACK_PLAN.md) |
| APK Android | File production ký sẵn 1.3.0, `versionCode` 6, 6.008.722 byte, SHA‑256 khớp manifest. Nghiệm thu điện thoại thật tiếp tục chờ chủ thiết bị tự cài. |

## Production ngày 2026-12-27 UTC

| Hạng mục | Kết quả kiểm live |
| --- | --- |
| Worker và Supabase | 06:42:52 UTC, health và CORS đạt. Hai REST có xác thực trả 200, truy cập thiếu xác thực trả 401. Lần nhận telemetry gần nhất của `ESP32_001` là `2026-12-09T17:11:25.263Z`. |
| WebSocket | Bắt tay có xác thực HTTP 101, subprotocol `iot-fire`, nhận `pong`. Chưa có frame telemetry mới. |
| Webhook | Cả telemetry, event và command-response trả 401 với yêu cầu thiếu xác thực và 400 với payload `null` đã xác thực. Ca kiểm này xác minh hợp đồng xác thực và kiểm tra đầu vào. |
| Firebase Hosting | 06:42:53 UTC, `/login` và `main-XRZEWNOC.js` trả 200. SHA‑256 entry khớp bản đã deploy. |
| EMQX | 06:43:38 UTC, Management API trả 200, ghi nhận 0 phiên. |
| Nghiệm thu ESP32 → EMQX → Worker → Supabase → Web | Chờ thiết bị thật gửi telemetry mới. Khởi động/watchdog của image mới, MQTT reconnect, frame realtime có payload, ACK sự kiện, Wi‑Fi dự phòng, SoftAP, BLE, provisioning tự động không nút và HW‑01–06 còn chờ nghiệm thu. Các kết quả host/build được kế thừa từ [ma trận Smart Connectivity](SMART_CONNECTIVITY_ACCEPTANCE.md). |

Worker, Firebase Hosting và Supabase V3 tiếp tục dùng bản production đã triển khai. Phiên này chỉ kiểm cloud và artifact, không deploy, chạy migration, sửa Rule Baseline V3, rebuild APK hoặc dùng ADB.
