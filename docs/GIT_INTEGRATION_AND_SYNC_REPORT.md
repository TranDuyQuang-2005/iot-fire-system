# Hợp nhất An Tâm và đồng bộ GitHub

## Checkpoint

| Mốc | Commit |
| --- | --- |
| `main` trước hợp nhất và nhánh `backup/an-tam-main-feb978c` | `feb978cb0b311111465c9922b4991c5edb470205` |
| Nguồn Smart Connectivity | `1ce786d11992eaaa0dbd8f0b6d473e1e9030691f` |
| Commit mã nguồn sau hợp nhất trên `main` | `545f5a0a30994fc8b5017d445ceb6e31c3ac7318` |

Báo cáo và điều chỉnh công cụ cấu hình theo từng đích build được ghi sau commit mã nguồn. Đối chiếu HEAD local với HEAD GitHub bằng `git rev-parse main` và `git ls-remote origin refs/heads/main`. [Nhánh main trên GitHub](https://github.com/TranDuyQuang-2005/iot-fire-system/tree/main) · [Commit tích hợp](https://github.com/TranDuyQuang-2005/iot-fire-system/commit/545f5a0a30994fc8b5017d445ceb6e31c3ac7318)

## Các nhánh và chồng lấn

| Nhánh | Kết quả |
| --- | --- |
| `fix/an-tam-rule-reliability` `0738bb3`, `fix/an-tam-durable-reliability` `7d2ddb8` | Đã là tổ tiên của Smart Connectivity. Kế thừa Rule Baseline V3, F02, F05, F11 và F16. |
| `feature/an-tam-digital-twin` `8767703`, `feature/an-tam-phase-1b-staging` `4623c97`, `research/an-tam-phase-2a-data` `e9ca4f6` | Đã là tổ tiên. Giữ mã, tài liệu, harness và kết quả tổng hợp. Các công cụ nghiên cứu chạy riêng. Staging tenancy yêu cầu cấu hình bật rõ ràng, môi trường Staging và dịch vụ loopback. |
| `test/an-tam-device-acceptance` `caa654a`, `test/an-tam-production-compat` `b8473ef` | Đã là tổ tiên. Kế thừa bản sửa watchdog, backend và Worker V3, ACK, persistent watermark và RESET có xác nhận hiện trường. |
| `test/an-tam-production-client` `3e73442` | Các thay đổi Web và luồng RESET đã có trong snapshot Smart Connectivity qua `d199406`. |
| `release/an-tam-android-1.1.1-candidate` `7a67638` | Delta riêng chỉ là phiên bản Android. Source và APK 1.3.0 versionCode 6 thay cho candidate 1.1.1. |
| `feature/an-tam-smart-connectivity` `1ce786d` | Tích hợp source, giữ UI, Pet, theme, biểu đồ, tiếng Việt/Anh và quản lý kết nối. Firmware giữ BLE NimBLE, SoftAP, Multi-WiFi, tự provisioning, NVS, outbox và layout hai app slot. |

Tích hợp bằng một commit source trên `main` cũ, giữ lịch sử nhánh gốc ở local. Changelog và workflow build image của `main` được giữ nguyên. Workflow chỉ chạy khi có tag phù hợp hoặc kích hoạt thủ công. Push nhánh `main` theo đợt này không khớp các trigger đó. Git không có đường dẫn chưa giải quyết.

Giữ toàn bộ nhánh và worktree cũ. Các worktree Phase 0B, 0C và production-client có thể xem xét dọn về sau, vì đã có checkpoint và sạch lúc kiểm. Giữ worktree Digital Twin, Phase 1B và Phase 2A cho nghiên cứu. Worktree Android 1.1.1 có hai file Gradle sửa cục bộ. Worktree nghiệm thu thiết bị có các thư mục cache Python chưa theo dõi. Các thay đổi này vẫn ở vị trí cũ. Các tệp chưa theo dõi ở worktree chính có đường dẫn trùng source tích hợp được bảo toàn trong `E:/iot-fire-system/outputs/antam-main-local-feb978c`, cùng danh sách checksum. Các tệp cục bộ khác giữ nguyên vị trí.

## Kiểm tra trước khi phát hành source

| Hạng mục | Kết quả |
| --- | --- |
| Header firmware local | Cấu hình Development tạo đủ header trên checkout sạch. Chạy lại giữ nguyên nội dung. Cả hai thư mục header đã được Git ignore. Production kiểm tra đúng EMQX, TLS 8883, thông tin MQTT và CA. Tham số `-Target` cho phép giữ các bộ cấu hình production đang dùng riêng ở PlatformIO và Arduino. |
| Arduino CLI | Build Development đạt với Arduino core 2.0.17 và các thư viện cùng phiên bản với PlatformIO. Flash chương trình dùng 1.265.821 / 1.310.720 byte. RAM tĩnh dùng 64.384 / 327.680 byte. |
| PlatformIO `esp32dev` | Build Development đạt. Flash chương trình dùng 1.291.373 / 1.310.720 byte. RAM tĩnh dùng 64.496 / 327.680 byte. Image kiểm thử 1.297.952 byte. Candidate production đã xác minh từ checkpoint cũ là 1.300.032 byte. |
| Rule Baseline V3 | File V3 và toàn bộ cây firmware/Arduino trùng `1ce786d`. Đối chiếu đủ 141 rule và 33 chuyển trạng thái. Kế thừa ngưỡng HOT 32/30 °C, các ngưỡng phát hiện cháy và cutoff 30 giây từ source đã kiểm. |
| Angular và .NET | Angular build đạt. Backend .NET build đạt, 0 cảnh báo và 0 lỗi. |
| Cloudflare Worker | TypeScript build đạt. 29/29 bài kiểm tra Vitest đạt. Source Worker và migration khớp checkpoint đã áp dụng production `f421e81`. Hai migration PostgreSQL V3 và kết quả tương thích đã xác minh được kế thừa. |
| Android | Cây frontend và Android trùng checkpoint APK 1.3.0. APK giữ nguyên, checksum và chứng thư khớp manifest. `apksigner verify` đạt và package là `com.iotfire.monitoring`, versionCode 6. |

Quét Gitleaks trên snapshot và các commit dự kiến push. Hai mẫu bị đánh dấu là SHA‑256 backup và SHA của một Git commit, đã đối chiếu từ vị trí khai báo. Đối chiếu thêm các đường dẫn thay đổi với giá trị xác thực production có sẵn trong bộ nhớ, không phát hiện trùng. Các ảnh chụp Android và trace thiết bị thật dạng NDJSON của đợt staging được giữ trong worktree nghiệm thu cũ. Git không đưa header thật, backup DPAPI, khóa ký hay APK vào commit tích hợp.

## Làm việc từ thư mục chính

Trong `E:/iot-fire-system`, dùng [hướng dẫn cấu hình firmware](../README.md) để chọn Development, Staging hoặc Production. PlatformIO build bằng `pio run -d firmware -e esp32dev`. Arduino mở sketch `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino`, dùng core 2.0.17 và các thư viện theo `firmware/platformio.ini`. Frontend chạy `npm ci` và `npm run build` trong `frontend`. Backend chạy `dotnet build backend/IotFire.Api.csproj` từ thư mục gốc. Worker chạy `npm ci`, `npm run build` và `npm test` trong `cloudflare/worker`.

Phiên này chỉ tích hợp source và build kiểm tra cục bộ. Production tiếp tục dùng Worker, Hosting và Supabase đã phát hành. Nghiệm thu tải ESP32 lúc reset, flash, Android thật và luồng telemetry theo firmware mới vẫn chờ [điều kiện phần cứng](smart-connectivity-release/FIRMWARE_HISTORY_AND_PRODUCTION_ACCEPTANCE.md).

## Rollback

Dùng `backup/an-tam-main-feb978c` để đối chiếu source trước hợp nhất. Nếu cần hoàn tác trên GitHub, revert các commit của đợt này từ mới đến cũ rồi push thường. Dùng kho tệp cục bộ đã lưu để khôi phục từng bản nháp theo checksum khi cần. Bản rollback Git nằm ngoài quy trình rollback firmware và cloud production.
