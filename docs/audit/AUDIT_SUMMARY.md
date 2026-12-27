# Tóm tắt kiểm toán An Tâm IoT Fire System

**Phạm vi** · Working tree `E:/iot-fire-system`, branch `main`, SHA `fa07a40d516af7780dfe508dd37741216409b049`. GitHub `main` có cùng SHA. Có thay đổi Angular local trước kiểm toán. Phiên bản ESP32 thật, APK đã cài và deployment production là `UNVERIFIED`.

| Hạng mục | Kết quả |
|---|---:|
| Rule | 132 |
| Ngưỡng và tham số có bằng chứng / `NOT_FOUND` | 115 / 11 |
| Điều kiện trạng thái | 33 gồm 23 đổi state, 9 giữ và 1 khởi tạo |
| Phát hiện | 5 P0, 11 P1, 9 P2, 3 P3 |
| Rule có bằng chứng test / một phần / chưa tìm thấy | 27 / 17 / 88 |

### Rule và ngưỡng cần giữ

- MQ-2 dùng chiều ADC thấp kích hoạt mạnh hơn. Gas bật khi **<2000**, tắt khi **>2600**, giữ cờ trong dải. Smoke critical khi **≤1300 ADC**. `firmware/include/config.h:40–42`, `firmware/src/main.cpp:182–191`.
- HIGH_RISK cần khói critical, DHT hợp lệ và dT/dt **≥0.35 °C/s**, giữ đủ **5000 ms** mới FIRE. Lửa active LOW xác nhận sau **1000 ms** theo tick **2000 ms** và có thể vào FIRE độc lập. HOT vào **≥40 °C**, giữ **>37 °C**; `TEMP_DANGER=50 °C` có khai báo, không dùng khi đánh giá state. `firmware/include/config.h:44–55`, `firmware/src/main.cpp:150–200,206–298`.
- FIRE có thể đi thẳng POST_FIRE. SUPPRESSING giữ khi còn lửa. POST_FIRE chỉ thoát khi reset an toàn hoặc xác nhận lửa trở lại. Safe hiện cần hết lửa thô **≥3000 ms** và AO **>1300**. Bảo toàn khóa quạt/bơm/còi theo state, ưu tiên an toàn trên AUTO/MANUAL và kiểm reset lại tại firmware. `firmware/src/main.cpp:212–257,303–392,529–541`.
- ESP32 quyết định state/mode. ASP.NET chuyển tiếp telemetry hợp lệ, lưu NORMAL/HOT ổn định theo 10 s mặc định, bỏ gate khi đổi state hoặc có mẫu nguy cơ. Angular/Android đọc state firmware; banner có OFFLINE/UNKNOWN và có thể gắn FIRE theo event mới. Cảm biến chỉ ảnh hưởng trình bày và avatar, không tính lại state. `backend/Services/MqttBackgroundService.cs:199–322`, `backend/Services/TelemetryPersistenceGate.cs:8–70`, `frontend/src/app/pages/dashboard/dashboard.component.ts:161–292`.

### Đối chiếu và P0

PlatformIO và Arduino IDE trùng byte ở entry point/config/types; cùng pin, ngưỡng, timer, MQTT, output và khóa. Khác cách build và cấu hình Wi-Fi cục bộ. Arduino IDE 2.3.10, CLI tích hợp 1.5.1, ESP32 core local 3.3.12. PlatformIO Core `UNVERIFIED`. [Chi tiết đối chiếu](FIRMWARE_COMPARISON.md).

| Phát hiện P0 | Bằng chứng chính |
|---|---|
| Bơm đang chạy MANUAL sang FIRE có thể mất mốc cut-off | `firmware/src/main.cpp:69–90,107–116,303–312` |
| Bơm có mốc hợp lệ bị latch OFF ở 30 s dù lửa còn, mức P0 nếu phụ thuộc bơm mô hình để dập cháy thật | `firmware/src/main.cpp:222–243,303–312,361–368` |
| Tick sensor 2 s có thể bỏ sót xung lửa dài hơn ngưỡng xác nhận 1 s | `firmware/src/main.cpp:150–160,198–200,814–820` |
| MQTT connect đồng bộ nằm trước safety tick và có thể trì hoãn điều khiển | `firmware/src/main.cpp:566–597,787–819` |
| Event khi mất MQTT hoặc publish lỗi có thể mất luôn, kéo theo alert/push từ xa bị thiếu | `firmware/src/main.cpp:599–648`, `backend/Services/MqttBackgroundService.cs:326–395` |

Các P1 đáng chú ý gồm timer HIGH_RISK dùng lại sau reset, ACK chưa khớp output, controller ASP.NET precheck theo dữ liệu DB, late response có thể ghi đè TIMEOUT và Worker legacy bác smokeLevel `CRITICAL`. [Danh sách phát hiện](AUDIT_FINDINGS.md).

### Kiểm thử, Digital Twin và AI

Bằng chứng test gồm gate ASP.NET, tích hợp local đã ghi lịch sử, Worker mock và smoke UI local. Ngưỡng/timer/actuator/command firmware chưa thấy suite kiểm thử tự động. Danh sách theo từng Rxxx có trong [báo cáo đầy đủ](RULE_ENGINE_AUDIT.md) và [danh mục rule](RULE_CATALOG.csv). Lần này không chạy lại test cũ.

Có thể dựng Virtual ESP32 từ [baseline JSON](RULE_BASELINE.json) theo input và clock giả, máy trạng thái và ma trận actuator. AI có thể nhận bản sao telemetry để chấm điểm độc lập, firmware tiếp tục giữ quyền state, reset, driver và khóa. Dữ liệu còn thiếu ground truth, calibration, source timestamp/sequence và quality/feedback để đánh giá model.

Git diff phát hiện 9 tệp frontend thay đổi trong lúc kiểm toán. Các tệp đó đã được rà soát lại. Kết quả bàn giao khớp HEAD, diff/status và SHA-256 của 197 tệp so với snapshot sau lần rà lại. Tác vụ kiểm toán chỉ ghi mười tệp báo cáo trong `docs/audit/`.
