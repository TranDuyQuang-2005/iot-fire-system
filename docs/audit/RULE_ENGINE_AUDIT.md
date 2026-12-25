# Kiểm toán rule engine An Tâm IoT Fire System

| Kết quả | Số lượng |
|---|---:|
| Rule trong danh mục | 132 |
| Ngưỡng và tham số tìm thấy | 115 |
| Tham số yêu cầu nhưng không thấy triển khai | 11 |
| Điều kiện trạng thái | 33 |
| Đổi state lúc chạy / giữ state / khởi tạo | 23 / 9 / 1 |
| Tổ hợp state × mode trong ma trận đầu ra | 14 |
| Phát hiện P0 / P1 / P2 / P3 | 5 / 11 / 9 / 3 |
| Rule có bằng chứng test / một phần / chưa tìm thấy | 27 / 17 / 88 |

[Danh mục rule](RULE_CATALOG.csv) chứa mã, điều kiện, đoạn source, chính sách nâng cấp và bằng chứng test từng rule. [Danh mục tham số](THRESHOLD_CATALOG.csv), [bảng chuyển trạng thái](STATE_TRANSITIONS.csv), [Mermaid](STATE_MACHINE.mmd), [ma trận đầu ra](ACTUATOR_CONTROL_MATRIX.csv) và [baseline JSON](RULE_BASELINE.json) diễn tả cùng checkout. CSV dùng UTF-8 BOM và có ô trích dẫn nhiều dòng theo chuẩn CSV.

### Phạm vi và phương pháp

- Đọc working tree tại `E:/iot-fire-system`, gồm hai firmware, ASP.NET, Cloudflare legacy, Angular, Android, schema/deployment, MQTT và công cụ. Các đường dẫn bằng chứng tương đối từ gốc repository; số dòng Angular thuộc working tree đã kiểm toán. Ưu tiên logic thực thi trong code.
- Mỗi rule là một quyết định hoặc nhóm hành vi cùng operation. Hai firmware trùng lõi được đếm một lần. Web và Android dùng chung Angular nên các rule chung đếm một lần; hành vi khác nhau ở ASP.NET và Worker đếm riêng. Cấu hình có cùng ngữ nghĩa như polarity hoặc tập giới hạn cùng DTO có thể nằm chung một hàng tham số. Hàng `NOT_FOUND` không tính vào số tham số tìm thấy. `TEMP_DANGER` có giá trị khai báo nên được tính, có chú thích không dùng.
- Đếm các nhánh máy trạng thái theo nguồn, đích và điều kiện khả thi, gồm cạnh giữ `HOLD` và entry `BOOT`. Đổi mode, connectivity, command request chưa áp dụng và lớp hiển thị UI nằm ngoài sơ đồ. `NOT_FOUND` = đã kiểm vùng mã dẫn chứng nhưng không tìm thấy triển khai hoặc test. `UNVERIFIED` = thiếu bằng chứng bản chạy, phần cứng, deployment hoặc provenance build.
- Kiểm toán tĩnh và xác thực cấu trúc hồ sơ. Dùng chứng cứ kiểm thử cũ khi có và ghi rõ nguồn. Không chạy lại test hệ thống, build, DB, broker hoặc thiết bị.

## 1. Repository, phiên bản và môi trường

| Hạng mục | Quan sát | Bằng chứng |
|---|---|---|
| Git local | `main`, `fa07a40d516af7780dfe508dd37741216409b049`. Có thay đổi Angular tracked/untracked từ trước, staged sạch | `git rev-parse HEAD`, `git --no-optional-locks status --porcelain=v1 --untracked-files=all` |
| GitHub | `origin/main` local và ref `refs/heads/main` trả về từ GitHub cùng SHA HEAD. Các chỉnh sửa frontend trong working tree đi ngoài SHA đã xác minh | `git rev-parse refs/remotes/origin/main`, `git ls-remote --heads origin refs/heads/main` |
| PlatformIO | `env:esp32dev`, platform espressif32, Arduino framework. Core PlatformIO `UNVERIFIED` do không thấy executable trong PATH/vị trí mặc định, config không pin version. Có artifact `firmware/.pio/build/esp32dev/firmware.bin`, 962736 byte, mtime UTC 2026-12-09 15:43:43; commit tạo artifact và firmware flash `UNVERIFIED` | `firmware/platformio.ini:1–12`, `firmware/src/main.cpp:650–678,718–750`, metadata artifact local |
| Arduino IDE | IDE **2.3.10**, Arduino CLI tích hợp **1.5.1**, board package ESP32 Arduino local **3.3.12**. Phiên bản sketch/firmware đang chạy trên ESP32 `UNVERIFIED`, telemetry không có build ID | Metadata `Arduino IDE.exe`, `arduino-cli version` tích hợp, thư mục `Arduino15/packages/esp32/hardware/esp32/3.3.12`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:650–678` |
| Backend | ASP.NET Core .NET 9, EF Core 9.x cho SQL Server/PostgreSQL, MQTTnet 4.x, Firebase Admin 3.7.1, SignalR `/iotHub` | `backend/IotFire.Api.csproj:3–17`, `backend/Program.cs:15–41,130–151` |
| Web và Android | Angular 20.3.35, SignalR client 8.0.7, Capacitor 8.6.2. Package `com.iotfire.monitoring`, versionName 1.0.1 và versionCode 2. Min SDK 24, target/compile 36. Có APK local v1.0.0/v1.0.1 và checksum Git cho v1.0.0; APK đã cài `UNVERIFIED` | `frontend/package.json:14–25`, `frontend/android/app/build.gradle:16–22`, `frontend/android/variables.gradle:1–5`, `release/` |
| Local | Compose có SQL Server 2022 và Mosquitto 2. Default backend SQL Server và MQTT local 1883, TLS off. `.env` dự án chọn MQTT cloud/TLS 8883. Tiến trình `sqlservr` xuất hiện trên máy; DB instance gắn với app `UNVERIFIED`. Mosquitto cấu hình thường cấm anonymous, bật persistence; smoke config riêng ngược lại | `docker-compose.yml:1–45,53–73`, `backend/appsettings.json:5–19`, `.env:5,7–8` (trường không bí mật), `mosquitto/config/mosquitto.conf:1–6`, `tools/mosquitto-smoke.conf:1–4` |
| Target production | Google Cloud chạy ASP.NET image GHCR, Supabase/Postgres, EMQX cloud/TLS 8883, Firebase push và Hosting. Default raw telemetry 10 s/30 ngày. GitHub workflow build image theo release tag hoặc dispatch. Image/backend, DB, ACL broker và FCM đang chạy `UNVERIFIED` | `docker-compose.gcp.yml:1–33`, `.github/workflows/build-backend-image.yml:3–35`, `firebase.json:1–21`, `GOOGLE_CLOUD_DEPLOYMENT.md:15–51`, `firmware/include/secrets.example.h:10–11` |
| Worker legacy | Cloudflare Worker/Durable Objects WebSocket, Supabase REST, EMQX webhook/API và FCM; tuyến đang chạy `UNVERIFIED`. Frontend hiện kết nối SignalR | `cloudflare/worker/src/index.ts:53–76,115–125,267–296`, `cloudflare/worker/src/realtime.ts:55–78`, `cloudflare/worker/README.md:1–7`, `frontend/src/app/core/realtime.service.ts:41–53` |
| Staging | `NOT_FOUND` file cấu hình staging độc lập trong compose, môi trường frontend, thư mục deploy và workflow. Hạ tầng staging ngoài repository `UNVERIFIED` | `docker-compose.yml`, `docker-compose.gcp.yml`, `deploy/gcp/`, `frontend/src/environments/`, `.github/workflows/build-backend-image.yml` |
| Thiết bị thật | Phiên bản flash, wiring, mức điện, calibration, ACL và hành vi khi triển khai `UNVERIFIED` | `firmware/include/config.h:4–60`, `firmware/src/main.cpp:650–678`; không có build ID hay phép đo từ thiết bị |

### Working tree trước khi kiểm toán

```text
 M frontend/angular.json
 M frontend/src/app/core/api.service.ts
 M frontend/src/app/core/realtime.service.ts
 M frontend/src/app/pages/dashboard/dashboard.component.css
 M frontend/src/app/pages/dashboard/dashboard.component.html
 M frontend/src/app/pages/dashboard/dashboard.component.ts
 M frontend/src/app/pages/login/login.component.css
 M frontend/src/app/pages/login/login.component.html
 M frontend/src/app/pages/login/login.component.ts
 M frontend/src/styles.css
?? frontend/scripts/antam-ui-smoke.cjs
?? frontend/src/app/presentation/appearance.ts
?? frontend/src/app/presentation/dashboard-view.ts
?? frontend/src/app/presentation/house.component.html
?? frontend/src/app/presentation/house.component.ts
?? frontend/src/app/presentation/sensor-chart.component.html
?? frontend/src/app/presentation/sensor-chart.component.ts
?? frontend/src/app/presentation/translations.ts
?? frontend/src/assets/antam/antam-house.webp
?? frontend/src/assets/antam/antam-run-atlas.webp
?? frontend/src/assets/antam/antam-walk-atlas.webp
?? frontend/src/assets/antam/en.svg
?? frontend/src/assets/antam/vi.svg
```

## 2. Cảm biến, ngưỡng và thời gian

| Tham số | Giá trị sử dụng | Bằng chứng |
|---|---|---|
| `SMOKE_CRITICAL_THRESHOLD` | **1300 ADC**, `mq2Analog <= 1300` | `firmware/include/config.h:42`, `firmware/src/main.cpp:191` |
| `TEMP_RATE_HIGH` | **0.35 °C/s**, `temperatureRate >= 0.35f`, cùng `dhtOk && smokeCritical` | `firmware/include/config.h:47`, `firmware/src/main.cpp:206–209` |
| `GAS_ON_THRESHOLD` / `GAS_OFF_THRESHOLD` | **2000 / 2600 ADC**. Khi gas false, **<2000** mới bật. Khi gas true, **>2600** mới tắt. 2000–2600 inclusive giữ cờ; ADC thấp kích hoạt mạnh hơn | `firmware/include/config.h:40–42`, `firmware/src/main.cpp:182–191` |
| `TEMP_FAN_ON` / `TEMP_FAN_OFF` | **40 / 37 °C**. Vào HOT khi `>=40`. Giữ HOT khi `>37` nếu DHT hợp lệ và các guard trước không đạt | `firmware/include/config.h:44–45`, `firmware/src/main.cpp:259–297` |
| `TEMP_DANGER` | **50 °C**. Có khai báo, `NOT_FOUND` đường dùng lúc chạy. Nhiệt riêng lẻ kiểm HOT | `firmware/include/config.h:46`, `firmware/src/main.cpp:206–216,259–297` |
| `FLAME_CONFIRM_MS` / `FLAME_CLEAR_MS` | **1000 / 3000 ms**, elapsed `>=`. Lửa active LOW, timer bắt đầu từ mẫu đầu quan sát tương ứng | `firmware/include/config.h:49–50`, `firmware/src/main.cpp:150–160,198–200,212–216` |
| `HIGH_RISK_CONFIRM_MS` | **5000 ms**, `now - highRiskStartedAt >= HIGH_RISK_CONFIRM_MS` khi tổ hợp còn đạt | `firmware/include/config.h:51`, `firmware/src/main.cpp:267–278` |
| `FIRE_TO_SUPPRESSING_MS` | **1000 ms** kể từ lúc vào FIRE, cần raw/confirmed ở tick xét | `firmware/include/config.h:52`, `firmware/src/main.cpp:231–243` |
| `PUMP_MAX_RUNTIME_MS` | **30000 ms**, `pumpOn && pumpStartedAt > 0 && elapsed >= 30000` tại tick. Hành vi latch ở mục 4 | `firmware/include/config.h:53`, `firmware/src/main.cpp:69–90,107–116,303–312` |
| Cadence | Sensor/telemetry/Serial **2000 ms**; OLED **500 ms**; đổi pha xanh **2000 ms**, pha cảnh báo **600 ms**. Đổi pha chỉ xét khi applyActuators chạy, nên 600 ms không tương đương chu kỳ thực trên firmware | `firmware/include/config.h:55–60`, `firmware/src/main.cpp:339–391,802–835` |

MQ-2 AO dùng ADC 12 bit và `ADC_11db`, 10 mẫu lấy trung bình nguyên, delay 5 ms sau từng mẫu. MQ-2 DO chỉ đọc và log. Nhiệt độ °C, ẩm %RH; cả hai phải khác NaN để `dhtOk`. Rate dùng Δ°C/Δs với mẫu DHT hợp lệ trước. Mẫu lỗi đặt rate=0 và giữ mốc cũ; mẫu hợp lệ tiếp theo có thể tính qua cả khoảng lỗi. `NOT_FOUND` ngưỡng ẩm riêng, tốc độ thay đổi khí, kiểm kẹt, phát hiện đứt dây và tuổi dữ liệu riêng cho mỗi cảm biến trong đường đọc. `firmware/src/main.cpp:138–200,729–737,749–762`, `firmware/include/types.h:19–30`.

Nếu tick đúng 2 s và không có mốc cũ, lửa thường xác nhận sau khoảng +2 s từ mẫu thấy lửa đầu; HIGH_RISK→FIRE +6 s từ mẫu tổ hợp đầu; hết lửa đủ clear tại khoảng +4 s từ mẫu mất lửa đầu; FIRE→SUPPRESSING khi có lửa sau khoảng +2 s từ entry FIRE. Đây là diễn giải từ vòng tick và toán tử timer. Thời điểm tín hiệu vật lý, phase sampling, độ trễ sensor và I/O mạng có thể làm lệch. `firmware/src/main.cpp:150–176,212–243,267–278,802–825`.

## 3. Máy trạng thái

`risk = smokeCritical && dhtOk && temperatureRate >= 0.35`. `safeAfterFire = !flameDetected && flameClearStartedAt > 0 && elapsedClear >= 3000ms && !smokeCritical`. Điều kiện safe chỉ cần lửa raw được clear và AO >1300. `firmware/src/main.cpp:206–216`.

| State | Cách vào, giữ, thoát | Phụ thuộc trước đó và ưu tiên | Bằng chứng |
|---|---|---|---|
| NORMAL | Khởi tạo, fallback hoặc reset an toàn từ POST_FIRE. Giữ nếu không confirmed/risk/gas, DHT lỗi hoặc T<40. Có thể sang HOT/WARNING/HIGH_RISK/FIRE | Đổi từ POST_FIRE giữ mode. Sau reset có thể đi thẳng FIRE theo tổ hợp nếu `highRiskStartedAt` còn từ sự cố cũ | `firmware/src/main.cpp:32–59,245–297,529–541` |
| HOT | Vào nếu DHT tốt, T≥40 và qua guard ưu tiên. Giữ T>37. Thoát NORMAL khi T≤37 hoặc DHT lỗi nếu không có guard khác; có thể sang WARNING/HIGH_RISK/FIRE confirmed | HOT dùng ngưỡng giữ 37. Tổ hợp mới phải đi HIGH_RISK trước do timer đã xóa trong nhánh nóng | `firmware/src/main.cpp:259–297` |
| WARNING | Sau khi loại confirmed/risk, gasDetected → WARNING. Khi không gas có thể HOT/NORMAL. Có thể sang HIGH_RISK hoặc FIRE confirmed | Gas nhớ cờ trong dải; không có thời gian giữ tối thiểu riêng. Timer HIGH_RISK bị xóa ở tick WARNING | `firmware/src/main.cpp:182–191,259–297` |
| HIGH_RISK | Tổ hợp đạt nhưng elapsed <5000 ms. Giữ nếu còn đạt. Đủ elapsed hoặc confirmed→FIRE. Tổ hợp mất thì reset timer rồi xét WARNING/HOT/NORMAL | Tổ hợp không cần nhiệt tuyệt đối cao; gián đoạn một tick được quan sát có thể hủy timer | `firmware/src/main.cpp:206–209,259–297` |
| FIRE | Confirmed từ nhóm thường/POST_FIRE hoặc đủ xác nhận HIGH_RISK. Còn raw/confirmed và elapsed ≥1000 ms→SUPPRESSING. Không lửa và safe→POST_FIRE trực tiếp. Các trường hợp khác giữ | FIRE theo tổ hợp có thể chưa từng thấy lửa raw. Bơm ON trừ latch với mọi mode | `firmware/src/main.cpp:69–90,231–276,361–368` |
| SUPPRESSING | Chỉ từ FIRE có lửa đủ thời gian. Có raw/confirmed giữ, hết raw và đạt safe→POST_FIRE, còn lại giữ | Runtime bơm hết làm đổi relay nhưng giữ state. `SUPPRESSING→FIRE` không có cạnh trong máy hiện tại | `firmware/src/main.cpp:222–243,303–312,361–368` |
| POST_FIRE | Từ FIRE hoặc SUPPRESSING khi safe. Lửa confirmed→FIRE, xóa cờ reset. Nếu resetRequested và safe→NORMAL; còn lại giữ | Ưu tiên lửa confirmed hơn reset. Raw chưa confirmed làm safe=false; cờ reset có thể chờ. Không tự thoát theo thời gian, gas/rate/heat không đi qua nhánh thường ở state này | `firmware/src/main.cpp:212–257,529–541` |

`setState` cập nhật previousState và stateEnteredAt chỉ khi đích khác state hiện hành. Đường HOT/WARNING→FIRE theo tổ hợp đã đủ timer không khả thi từ state nhất quán vì trước đó đã xóa timer; cạnh FIRE theo lửa xác nhận vẫn có. T≥40 tại HOT thuộc nhánh giữ >37. Tất cả bảy enum đi vào được. `UNKNOWN` là fallback serialization/trình bày; `OFFLINE` là connectivity và trạng thái trình bày. `firmware/include/types.h:4–17,41–51`, `firmware/src/main.cpp:69–90,259–297`, `frontend/src/app/pages/dashboard/dashboard.component.ts:161–175,227–249`.

| Tình huống | Hành vi trong nhóm thường |
|---|---|
| Chỉ khói, kể cả AO≤1300 | WARNING khi gasDetected, smokeLevel có thể CRITICAL nhưng không HIGH_RISK nếu thiếu DHT hợp lệ hoặc rate |
| Chỉ lửa hoặc flame có lửa mà MQ-2 không phát hiện | FIRE khi flameConfirmed, không cần MQ-2 hoặc nhiệt độ làm điều kiện đồng thời |
| Chỉ nhiệt cao | HOT theo hysteresis và DHT; AUTO bật quạt, MANUAL theo request. Nhiệt 50 °C riêng lẻ không vào FIRE |
| Khói và nhiệt cao nhưng rate chậm | WARNING; quạt/bơm OFF. Nếu AO critical, DHT hợp lệ và rate đủ, HIGH_RISK rồi FIRE khi đạt timer |
| Xung lửa ngắn | Có thể không thấy giữa hai tick. Nếu chỉ đọc một mẫu active hoặc chưa đủ thời gian, chưa confirmed. Tick thấy hết lửa xóa cờ/timer confirm |
| Nhiều cảm biến cùng bất thường | Confirmed thắng risk, risk thắng gas, gas thắng nhiệt. FIRE/SUPPRESSING/POST_FIRE ưu tiên logic riêng |
| DHT lỗi/thiếu | Không HOT/HIGH_RISK theo DHT, lửa/gas độc lập, có thể fallback NORMAL. T/H đều null trên MQTT, dhtOk=false |
| Đầu vào không đổi hoặc sai mức | Không có kiểm stuck hoặc age. AO thấp có thể giữ WARNING, lửa stuck LOW có thể được xác nhận, stuck HIGH mất kênh lửa. Cấp lỗi backend dựa trên contract như mục 5 |

Dẫn chứng tình huống `firmware/src/main.cpp:150–200,206–298,315–368,650–668`. Mất mạng không đổi state/mode; loop vẫn gọi logic local sau I/O. Reconnect đồng bộ có thể kéo trễ loop, event không được replay. `firmware/src/main.cpp:566–597,599–648,802–825`.

## 4. Actuator, khóa và command

| State | AUTO | MANUAL | Bằng chứng |
|---|---|---|---|
| NORMAL | Quạt/bơm/còi/đỏ OFF, xanh đổi pha | Quạt theo request, bơm theo request nếu không latch, còi theo override/request, đèn như AUTO | `firmware/src/main.cpp:303–327,382–391` |
| HOT | Quạt ON, bơm/còi/đỏ OFF, xanh đổi pha | Quạt theo request, bơm OFF, còi theo override/request, đèn như AUTO | `firmware/src/main.cpp:329–337,382–391` |
| WARNING | Quạt/bơm/xanh OFF, còi và đỏ theo pha cảnh báo | Còi có override; override bỏ cập nhật pha, đỏ có thể đứng ON/OFF | `firmware/src/main.cpp:339–352,382–391` |
| HIGH_RISK | Quạt/bơm/xanh OFF, còi/đỏ ON | Cùng hành vi | `firmware/src/main.cpp:354–359,382–391` |
| FIRE/SUPPRESSING | Quạt/xanh OFF, còi/đỏ ON, bơm ON khi latch mở | Cùng hành vi | `firmware/src/main.cpp:303–312,361–368,382–391` |
| POST_FIRE | Quạt/bơm/xanh OFF; đỏ ON; còi theo pha cảnh báo | Cùng output theo tick. BUZZER_ON có thể bật tức thời trước tick nếu MANUAL | `firmware/src/main.cpp:370–391,493–503` |

Quạt GPIO25, bơm 21, còi 19, đỏ 13, xanh 14 active HIGH. OLED SH1106G địa chỉ 0x3C trên SDA/SCL 32/33. Chỉ cập nhật nếu init thành công, hiện state/mode, T/H hay DHT ERROR, MQ2 AO/gas, lửa raw, quạt và bơm. Serial thêm DO, độ dốc, critical, confirmed, còi, Wi-Fi/MQTT. Không thấy E-stop, LED vàng hay feedback phần cứng trong sơ đồ pin/vòng điều khiển. `firmware/include/config.h:6–34`, `firmware/src/main.cpp:97–136,684–743,749–785`.

Giới hạn bơm kiểm trước switch. `pumpOn()` chỉ đặt mốc tại cạnh OFF→ON. `setState()` reset latch/timestamp khi vào FIRE mới hoặc NORMAL/HOT/WARNING/HIGH_RISK; latch giữ qua SUPPRESSING/POST_FIRE. Như vậy một lần chạy hợp lệ có thể latch OFF ở 30 s khi lửa còn, nhưng bơm MANUAL đang ON lúc vào FIRE có thể mất mốc và không bị cut-off. Reboot xóa biến RAM, boot NORMAL/AUTO và ép GPIO OFF. Reconnect không xóa yêu cầu thủ công. `firmware/src/main.cpp:32–59,69–90,107–116,303–312,749–820`.

| Lệnh | Guard và kết quả firmware | Bằng chứng |
|---|---|---|
| SET_AUTO_MODE | Mọi state. AUTO, xóa fan/pump/buzzer requests và override còi | `firmware/src/main.cpp:434–442` |
| SET_MANUAL_MODE | Mọi state. MANUAL, xóa override còi, giữ các request | `firmware/src/main.cpp:444–449` |
| FAN_ON | Reject WARNING/HIGH_RISK/FIRE/SUPPRESSING. Còn lại MANUAL/request ON; POST_FIRE vẫn ép quạt OFF | `firmware/src/main.cpp:370–372,416–421,451–460` |
| FAN_OFF | Mọi state. MANUAL/request OFF | `firmware/src/main.cpp:462–467` |
| PUMP_ON | Chỉ NORMAL. MANUAL/request ON; latch có thể giữ relay OFF | `firmware/src/main.cpp:315–319,469–479` |
| PUMP_OFF | Reject FIRE/SUPPRESSING; còn lại MANUAL/request OFF | `firmware/src/main.cpp:481–491` |
| BUZZER_ON | MANUAL. Ghi request/override và bật tức thời; tick áp lại output theo state | `firmware/src/main.cpp:493–503,303–379` |
| BUZZER_OFF | MANUAL tại NORMAL/HOT/WARNING. HIGH_RISK/FIRE/SUPPRESSING reject và ép còi ON. POST_FIRE reject riêng | `firmware/src/main.cpp:505–527` |
| RESET_ALARM | POST_FIRE và safe. ACK khi đặt cờ, tick sau kiểm lại, lửa confirmed ưu tiên | `firmware/src/main.cpp:245–257,529–541` |

Command parse JSON lỗi hoặc không nhận dạng trả REJECTED. Firmware subscribe một topic thiết bị, so sánh topic, command phân biệt hoa thường và không dedupe commandId/TTL. ACK cho biết handler đã nhận hoặc áp phần việc của lệnh, không xác nhận vật lý cho quạt/bơm. Không có LWT/queue offline ứng dụng. `firmware/src/main.cpp:397–554,590–612,650–678,814–820`.

## 5. Backend, MQTT, Web và Android

### ASP.NET Core

1. **State có thẩm quyền.** MQTT handler bỏ retained, kiểm topic/deviceId, enum state/mode/smoke, field bắt buộc; temp/hum cho phép null. Dùng state firmware (phát `state` và `systemState`), không suy từ AO/T, event không gán state/mode vào Device. UTC `receivedAt` đặt tại backend. `backend/DTOs/Contracts.cs:16–66`, `backend/Services/MqttBackgroundService.cs:40–47,143–185,199–322,326–395`.
2. **Realtime và lấy mẫu.** Mọi packet hợp lệ phát `TelemetryUpdated` trước gate lưu DB. Lần đầu, đổi state và mọi mẫu WARNING/HIGH_RISK/FIRE/SUPPRESSING/POST_FIRE xin lưu ngay; NORMAL/HOT ổn định theo thiết bị ở ≥10 s mặc định, dùng đồng hồ monotonic và timestamp lần thử/lưu. Một lease/device, force đến lúc bận đánh pending-immediate cho packet sau. DB lưu Device LastSeen/state/mode và reading; packet lỗi persist không có backfill. `backend/Services/TelemetryPersistenceGate.cs:8–70`, `backend/Services/MqttBackgroundService.cs:219–322,494–514`.
3. **Retention/health.** Raw retention local mặc định tắt, GCP bật; xóa reading có ReceivedAt trước cutoff 30 ngày mặc định, delay đầu 2 phút rồi mỗi ngày. `/health` kiểm DB connectivity và MQTT, Firebase báo riêng. `backend/Services/TelemetryRetentionService.cs:11–48`, `backend/Program.cs:134–151`, `backend/appsettings.json:33–38`, `docker-compose.gcp.yml:27–29`.
4. **Alert và Firebase.** Lưu tất cả event hợp lệ, alert SQL nếu severity CRITICAL/HIGH/WARNING. `DeviceStateChanged` và `AlertCreated` phát với mọi event đã lưu; FIRE_DETECTED thêm `FireDetected`. Push cho SMOKE_WARNING, HIGH_RISK, FIRE_DETECTED, FIRE_SUPPRESSING, FIRE_CLEARED, và kết nối ONLINE/OFFLINE. HIGH_TEMPERATURE tạo alert nhưng không map FCM. Khử push liền kề nếu eventType cùng loại với event gần nhất của device; service giới hạn cùng key eventType:eventId dưới 1 phút trong RAM. Không dedupe Event/Alert row. `backend/Services/MqttBackgroundService.cs:258–277,326–395,449–489`, `backend/Services/PushNotificationService.cs:25–35,46–135`, `backend/Data/AppDbContext.cs:43–62`.
5. **Quyền, acknowledge và command.** JWT có issuer, audience, lifetime và chữ ký; Hub và read API authorize. Command/mode/reset role ADMIN, allowlist 9 lệnh, guard offline và state/mode trên bản sao trong DB. Acknowledge POST/legacy PUT theo row id, principal đã đăng nhập, ghi time/user và không đổi firmware. RESET safety do firmware quyết định. Push token register thuộc user hiện tại, unregister giới hạn owner. `backend/Program.cs:82–123`, `backend/Hubs/IotHub.cs:6–8`, `backend/Controllers/DevicesController.cs:71–159`, `backend/Controllers/AlertsController.cs:8–50`, `backend/Controllers/PushController.cs:15–75`.
6. **Kết quả command.** Ghi SENT trước publish QoS1 rồi HTTP202; publish lỗi FAILED/503. Response ghép topic/device/commandId, EXECUTED→ACKNOWLEDGED, chỉ nhận ACKNOWLEDGED/REJECTED/FAILED và emit `CommandStatusChanged`. TIMEOUT cho SENT/PENDING requestedAt `< cutoff` 15 s mặc định. Late response có thể ghi đè TIMEOUT hoặc trạng thái terminal, không đối chiếu loại lệnh. `backend/Controllers/DevicesController.cs:117–139`, `backend/Services/MqttBackgroundService.cs:398–446,516–563`.
7. **Tuổi và thứ tự.** Offline mặc định 10 s, chọn DB ONLINE cũ và loại nếu LastSeen runtime fresh. Offline ghi event WARNING, không thêm Alert row ở sweep, rồi SignalR/FCM. Quét offline/command sau MQTT connect mỗi vòng 3 s; lỗi backoff 2–60 s có thể trì hoãn sweep. Dữ liệu accepted không có kiểm source sequence/boot ID/uptime, nên đến muộn hoặc trùng có thể đảo snapshot và tạo thêm event/alert/reading theo gate. `backend/Services/MqttBackgroundService.cs:76–99,143–175,219–222,278–395,449–547`.

### Cloudflare Worker legacy

- Xác thực webhook riêng, JSON ≤64 KiB, kiểm enum và kiểu. Worker chấp nhận smokeLevel NORMAL/WARNING/**DANGER**; từ chối **CRITICAL** mà hai firmware phát. DO/Supabase dùng arrival clock, không kiểm thứ tự bản tin nguồn. `cloudflare/worker/src/index.ts:31–36,53–76`, `cloudflare/worker/src/validation.ts:3–48`, `cloudflare/worker/src/runtime.ts:12–37`.
- Lưu lần đầu, ≥10 s mặc định, và khi đổi state hoặc bất cứ mẫu ở nhóm critical list. Runtime timestamp được cập nhật trước DB; realtime chờ persistence khi cần. Offline khi elapsed ≥15 s mặc định, event offline WARNING tạo alert qua persistEvent. Cron retention chỉ SensorReadings. WebSocket thô `/realtime` theo device, khác handshake SignalR. `cloudflare/worker/src/realtime.ts:28–85`, `cloudflare/worker/src/data.ts:33–93`, `cloudflare/worker/src/runtime.ts:17–37`, `cloudflare/worker/src/index.ts:272–275,292–296`.
- Lệnh ADMIN, xác nhận online và snapshot DO, state/mode fallback DB, cùng bộ guard actuator và RESET delegate. EMQX HTTP publish QoS1 non-retained. Response match commandId/device và cập nhật kết quả, không có timeout sweep. FIRE_DETECTED chỉ `FireDetected`, các event khác `AlertCreated`. Acknowledge bởi principal đã login. Push chọn tối đa 25 token active, không dedupe loại liền kề như ASP.NET. `cloudflare/worker/src/index.ts:64–95,115–178,231–257,292–296`, `cloudflare/worker/src/fcm.ts:65–82`.

### Web và Android

- Logic chung Angular ưu tiên `latest.systemState ?? latest.state ?? device.currentState ?? 'UNKNOWN'`. Nhiệt/AO dùng cho hiển thị. Avatar `NORMAL` warm ở 35 °C, không đổi alert/state/command guard. `telemetryLive` cần ONLINE, transport live, snapshot và không lỗi fetch. Banner giữ WARNING/critical khi stale và có thể gắn FIRE từ event mới cùng device khi currentState chưa critical. GitHub có cùng ưu tiên currentState chính; `telemetryLive`, `visibleState`, `bannerState` và dashboard giao diện mới thuộc diff local. `frontend/src/app/pages/dashboard/dashboard.component.ts:149–292,394–436`, `frontend/src/app/pages/dashboard/dashboard.component.html:58–67,144–146`, `frontend/src/app/presentation/dashboard-view.ts:6–14,50–57`.
- SignalR tự reconnect [0,2000,5000,10000] ms, bổ sung retry sau 5000 ms và reload latest/history khi nối lại. Reconnect sau lần kết nối đầu còn reload activity, hủy request event trước khi nạp và giữ ba mục mới nhất trên Home. Web local proxy tương đối; native theo mobile URL, start lại khi app active/mạng lên và còn login. Snapshot cũ hơn theo receivedAt không thay latest; cùng timestamp có thể ghi đè. Chart merge theo receivedAt+uptime, bỏ giờ invalid, DHT lỗi thành null, gap >25 s. Event connectivity không có timestamp guard giống telemetry. `frontend/src/app/core/realtime.service.ts:14–78`, `frontend/src/environments/environment.ts:1–14`, `frontend/src/app/core/mobile-lifecycle.service.ts:17–29`, `frontend/src/app/pages/dashboard/dashboard.component.ts:384–414,486–573,610–627`, `frontend/src/app/presentation/dashboard-view.ts:30–57`, `frontend/src/app/presentation/sensor-chart.component.ts:9,75–96`.
- UI panel ADMIN, guard offline/busy và state/mode; RESET chỉ khả dụng POST_FIRE. UI không chạy timer pending hoặc đối chiếu commandId, response cùng device bỏ busy; nếu hụt response có thể kẹt, nếu response khác có thể nhầm. `frontend/src/app/pages/dashboard/dashboard.component.html:218–230`, `frontend/src/app/pages/dashboard/dashboard.component.ts:422–436,760–877`.
- AlertCreated và FCM foreground vào cùng hàm nhận; FireDetected giữ banner riêng. Dedupe tối đa 100 eventId trong RAM. Đã đọc local lưu tối đa 500 ID, hoặc lấy IsAcknowledged từ API; thao tác đọc không gọi acknowledge. Android lần đầu hỏi quyền nếu caller cho phép, ba kênh push importance 5/4/3, lưu token secure storage, nhận foreground hoặc mở notification tới route. `frontend/src/app/pages/dashboard/dashboard.component.ts:384–421,575–582,647–670,692–721`, `frontend/src/app/core/push-notification.service.ts:34–148`, `frontend/src/app/core/api.service.ts:9–35`.

## 6. Đối chiếu firmware

Hai entry point, `config.h` và `types.h` trùng byte từng cặp. Cùng pin và polarity, ngưỡng, máy trạng thái, timer, giao thức MQTT, AUTO/MANUAL, logic offline và relay. Build dùng toolchain khác, dependency chưa có manifest khóa chung. Tệp Wi-Fi cấu hình build local khác giá trị, các macro MQTT đối chiếu bằng nhau và CA trùng byte. Hash và bảng từng hạng mục có trong [FIRMWARE_COMPARISON.md](FIRMWARE_COMPARISON.md).

## 7. Kiểm thử và mức bằng chứng

| Mức | Cách hiểu |
|---|---|
| CÓ | Có test source hoặc báo cáo local trước đó kiểm hành vi chính, chưa hàm ý mọi biên đã được kiểm |
| MỘT_PHẦN | Chỉ kiểm một phần rule hoặc lớp liền kề, ví dụ UI mock command/status mà không thực thi firmware |
| NOT_FOUND | Không tìm thấy test tương ứng trong source và tài liệu kiểm thử đã xem |

| Mức | Thành phần | ID rule |
|---|---|---|
| CÓ | ASP.NET | R055, R056, R057, R058, R062, R064, R066, R087 |
| CÓ | Cloudflare legacy | R088, R090, R092, R094, R095, R104, R105 |
| CÓ | Web/Android | R107, R108, R110, R111, R112, R115, R116, R118, R119 |
| CÓ | Hạ tầng | R123 |
| CÓ | Công cụ | R125 |
| CÓ | Cloudflare legacy | R129 |
| MỘT_PHẦN | ASP.NET | R059, R061, R065, R068 |
| MỘT_PHẦN | Cloudflare legacy | R089, R091, R093, R098, R102 |
| MỘT_PHẦN | Web/Android | R106, R113, R114, R117, R120 |
| MỘT_PHẦN | ASP.NET | R128 |
| MỘT_PHẦN | Web/Android | R131, R132 |
| NOT_FOUND | Firmware | R001, R002, R003, R004, R005, R006, R007, R008, R009, R010, R011, R012, R013, R014, R015, R016, R017, R018, R019, R020, R021, R022, R023, R024, R025, R026, R027, R028, R029, R030, R031, R032, R033, R034, R035, R036, R037, R038, R039, R040, R041, R042, R043, R044, R045, R046, R047, R048, R049, R050, R051, R052, R053, R054 |
| NOT_FOUND | ASP.NET | R060, R063, R067, R069, R070, R071, R072, R073, R074, R075, R076, R077, R078, R079, R080, R081, R082, R083, R084, R085, R086 |
| NOT_FOUND | Cloudflare legacy | R096, R097, R099, R100, R101, R103 |
| NOT_FOUND | Web/Android | R109 |
| NOT_FOUND | Android | R121, R122 |
| NOT_FOUND | Hạ tầng | R124 |
| NOT_FOUND | Công cụ | R126 |
| NOT_FOUND | ASP.NET | R127 |
| NOT_FOUND | Công cụ | R130 |

- `tools/IotFire.TelemetrySamplingVerifier/Program.cs:6–52` kiểm gate bằng mẫu giả, gồm 15 lần nhận, 3 insert NORMAL, FIRE bypass, chuyển HOT, per-device và concurrency. `AUDIT_GCP_REALTIME_2026-12-09.md:78–164` ghi tích hợp local Postgres/Mosquitto/JWT/SignalR, 14 packet state, Angular và fault injection. Không chạy lại.
- Worker có unit/fixture auth, schema và runtime, integration mock webhook/command/response/telemetry và FCM format. Không thấy ca `CRITICAL` end-to-end từ firmware thật. `cloudflare/worker/test/fixtures.ts:5–22`, `cloudflare/worker/test/validation.test.ts:6–19`, `cloudflare/worker/test/runtime.test.ts:9–19`, `cloudflare/worker/test/integration.test.ts:12–96`.
- `frontend/scripts/antam-ui-smoke.cjs:184–339,400–468` hiện untracked, kiểm UI state/mode, guard/response mock, toast dedupe và history/reconnect. `frontend/scripts/signalr-smoke.mjs:5–45` chờ event từ hub đang chạy. Test Android trong repo chỉ là mẫu phép cộng và package string. `frontend/android/app/src/test/java/com/getcapacitor/myapp/ExampleUnitTest.java:10–18`, `frontend/android/app/src/androidTest/java/com/getcapacitor/myapp/ExampleInstrumentedTest.java:17–25`.
- Firmware sensor/state machine/actuator/command chưa thấy suite thực thi các nhánh an toàn. Trace JSON mang trạng thái `EXPECTED_FROM_SOURCE` cho biên ADC, NaN, xung lửa, vào/tháo cháy, runtime bơm, ACK, mất mạng, schema mismatch, late response và banner. Xem `firmware/src/main.cpp:138–554,802–835`, [phát hiện](AUDIT_FINDINGS.md) và [baseline](RULE_BASELINE.json).

Đối chiếu tài liệu. README mô tả kịch bản flame ≥1 s và bật bơm khi FIRE, trong khi nguồn còn phase sampling và latch 30 s. Mốc reset safe chỉ xét clear lửa và AO >1300; §TEMP_DANGER§ 50 °C không có đường đánh giá. Nhánh trực tiếp FIRE→POST_FIRE, timer risk còn qua reset và pha WARNING đứng vì override không được mô tả chi tiết trong danh sách kịch bản. §README.md:80–108,286–313§, §firmware/src/main.cpp:150–160,212–278,303–312,339–352,361–368§.

## 8. Digital Twin và AI Risk Engine

Có thể xây Virtual ESP32 bằng cách dùng lại `SensorSnapshot`, `ActuatorState`, `SystemState`, `SystemMode`, cấu hình và DTO. Tách các hàm `readSensors`, `evaluateStateMachine`, `applyActuators`, `handleCommand` và publisher qua clock/ADC/DHT/GPIO/MQTT giả trong thiết kế sau. Replay theo đúng thứ tự network→sensor→evaluate→actuators→event→telemetry, giữ cả trạng thái/timer trung gian và trace lỗi hiện hành. `firmware/include/types.h:4–55`, `firmware/src/main.cpp:69–297,303–554,599–678,802–835`.

| Phạm vi | Baseline và bằng chứng |
|---|---|
| Rule bắt buộc bảo toàn | ADC hướng thấp và các biên hysteresis; lửa xác nhận độc lập; điều kiện phối hợp khói critical/DHT/rate; thứ tự ưu tiên; các điều kiện giữ và reset sau cháy; fan OFF ở WARNING/HIGH_RISK/FIRE/SUPPRESSING/POST_FIRE; bơm ON thủ công chỉ NORMAL, OFF bị khóa FIRE/SUPPRESSING; khóa còi critical; giới hạn bơm/latch và quyền điều khiển firmware. Bảo toàn xác minh role/thiết bị của backend và logic local khi mất mạng. `firmware/src/main.cpp:138–298,303–541,802–825`, `backend/Controllers/DevicesController.cs:71–115` |
| Rule có thể nghiên cứu | Clock/I/O độc lập, quá trình xác nhận theo phase, quality/age, source sequence, ACK/apply, mốc latch bơm, safeAfterFire, offline/dedupe. Giữ trace hiện hành làm mốc, đổi hành vi bằng quyết định phê duyệt riêng. `firmware/src/main.cpp:69–90,138–216,303–312,529–541,802–825`, `backend/Services/MqttBackgroundService.cs:219–322,398–547` |
| Đầu vào AI hiện có | T, RH, rate, smokeRaw/level, flame raw/confirmed, dhtOk, RSSI, uptime và backend receivedAt. State/mode/actuators hỗ trợ phân tầng và đánh giá. Dữ liệu DHT lỗi cần mask; ADC là tín hiệu có hướng thấp; tránh dùng state/actuator tương lai làm đặc trưng dự báo. `firmware/src/main.cpp:650–678`, `backend/Services/MqttBackgroundService.cs:219–251,292–311` |
| Dữ liệu còn thiếu | Ground truth độc lập, nhãn đủ cháy/không cháy, calibration/tuổi sensor, môi trường, timestamp nguồn/boot ID/sequence, kênh chất lượng độc lập từng cảm biến, feedback lực/lưu lượng và mô tả diễn tiến sự cố. DB sampling thay theo state và mất mẫu khi lỗi/offline, nên chưa đủ để kết luận chất lượng model. `firmware/src/main.cpp:179–200,650–678`, `backend/DTOs/Contracts.cs:16–50`, `backend/Services/TelemetryPersistenceGate.cs:28–59` |
| Tích hợp độc lập | Đọc bản sao telemetry/event, đưa score/lý do sang kênh phân tích riêng, shadow và so ground truth. Hợp đồng giữ firmware có quyền duy nhất về state/mode chính, guard, reset/latch, relay và command. Lớp AI không publish topic điều khiển hoặc ghi đè trạng thái an toàn. `firmware/include/config.h:65–69`, `firmware/src/main.cpp:219–392,529–541,650–678`, `backend/Services/MqttBackgroundService.cs:219–322,551–563` |

Test dự kiến có ba lớp. Unit replay với tick/clock giả và kiểm state/timer/GPIO/ACK/event. Contract test dùng payload thật theo schema và transport giả để kiểm thứ tự, trùng, timeout và recovery. UI mock cùng các event/reading giả kiểm currentState, banner, Chart, FCM foreground và điều khiển. Chỉ dùng namespace/endpoint test riêng.

## 9. Bằng chứng Git trước và sau

Hai ảnh chụp đầu tiên giữ nguyên HEAD/branch, index diff và danh sách Git status ngoài báo cáo, nhưng byte diff unstaged đổi từ `00ea1838be2b2d87905e263e186c0c398dac20b49e123a6ea1858bced99bd0cb` sang `3f5892ef87c49eaf003783dc978bfb6b0a97258df426e2633b668b5edebbd59e`. SHA-256 cho biết 9 đường dẫn frontend thay đổi trong thời gian kiểm toán. Các thao tác ghi của kiểm toán chỉ đi vào `docs/audit/`; nguồn viết các thay đổi frontend `UNVERIFIED`. Đã đọc lại các tệp thay đổi, cập nhật đoạn mã/số dòng và dùng snapshot đã rà soát lần cuối cho bảng/UI. Phần khác không đổi trong phạm vi manifest 197 tệp.

```text
frontend/scripts/antam-ui-smoke.cjs
frontend/src/app/pages/dashboard/dashboard.component.css
frontend/src/app/pages/dashboard/dashboard.component.html
frontend/src/app/pages/dashboard/dashboard.component.ts
frontend/src/app/presentation/house.component.html
frontend/src/app/presentation/house.component.ts
frontend/src/app/presentation/sensor-chart.component.ts
frontend/src/app/presentation/translations.ts
frontend/src/styles.css
```

Tại kiểm tra bàn giao, HEAD/branch, status ngoài `docs/audit/`, byte diff index/working tree ngoài thư mục báo cáo và SHA-256 197 tệp đều khớp với snapshot sau lần đọc lại. Staged diff `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`. Mười tệp mới thuộc `docs/audit/`; đây là toàn bộ các thay đổi do tác vụ kiểm toán tạo trong repository. Không nạp firmware, gửi lệnh, sửa DB/cấu hình hay deploy/restart.

Kết thúc ở báo cáo kiểm toán. Các thay đổi hệ thống chờ phê duyệt.
