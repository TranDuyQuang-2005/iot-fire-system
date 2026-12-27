# Phát hiện kiểm toán rule engine An Tâm

Mức P0 dành cho rủi ro trực tiếp đối với phát hiện, báo cháy hoặc thiết bị xử lý. P1 là lỗi nghiệp vụ, P2 là độ tin cậy/bảo trì, P3 là tài liệu. Mức ưu tiên xét đường thực thi và tiền đề nêu tại từng mục. Hậu quả ngoài phần mềm và môi trường chạy là UNVERIFIED.

| P0 | P1 | P2 | P3 |
|---:|---:|---:|---:|
| 5 | 11 | 9 | 3 |

## F01 · P0 · Bơm đang chạy thủ công có thể mất giới hạn runtime khi vào FIRE

Từ NORMAL/MANUAL với bơm đang ON, setState(FIRE) xóa pumpStartedAt. applyActuators gọi pumpOn nhưng flag đã ON nên không lấy mốc mới. Guard sau đó yêu cầu pumpStartedAt>0, không giới hạn lần chạy liên tục này.

Bằng chứng  `firmware/src/main.cpp:69–90`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:69–90`, `firmware/src/main.cpp:107–116`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:107–116`, `firmware/src/main.cpp:303–312`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:303–312`, `firmware/src/main.cpp:361–367`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:361–367`

    firmware/src/main.cpp:69 void setState(SystemState nextState) {
    firmware/src/main.cpp:70 if (nextState == systemState) return;
    firmware/src/main.cpp:107 void pumpOn() {
    firmware/src/main.cpp:108 if (!actuators.pumpOn) pumpStartedAt = millis();
    firmware/src/main.cpp:303 void applyActuators() {
    firmware/src/main.cpp:304 const unsigned long now = millis();
    firmware/src/main.cpp:361 case SystemState::FIRE:
    firmware/src/main.cpp:362 case SystemState::SUPPRESSING:

Đề xuất  Giữ một timestamp bắt đầu độc lập với đổi trạng thái. Mô phỏng cạnh NORMAL/MANUAL ON→FIRE→SUPPRESSING với clock qua 30 s.

Kiểm thử liên quan  NOT_FOUND

## F02 · P0 · Bơm bị cắt sau 30 giây dù lửa còn, theo chính sách mô hình

Với timestamp hợp lệ và lửa còn, latch bắt buộc bơm OFF khi >=30 s. FIRE/SUPPRESSING vẫn giữ, còi/đỏ còn bật, không có trạng thái riêng hoặc sự kiện latch. Mức P0 nếu phụ thuộc bơm này để dập cháy thật.

Bằng chứng  `firmware/include/config.h:53`, `arduino/IotFireSystem_ArduinoIDE/config.h:53`, `firmware/src/main.cpp:69–90`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:69–90`, `firmware/src/main.cpp:222–243`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:222–243`, `firmware/src/main.cpp:303–312`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:303–312`, `firmware/src/main.cpp:361–367`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:361–367`, `firmware/src/main.cpp:625–647`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:625–647`

    firmware/include/config.h:53 constexpr unsigned long PUMP_MAX_RUNTIME_MS = 30000;
    firmware/src/main.cpp:69 void setState(SystemState nextState) {
    firmware/src/main.cpp:70 if (nextState == systemState) return;
    firmware/src/main.cpp:223 if (systemState == SystemState::SUPPRESSING) {
    firmware/src/main.cpp:303 void applyActuators() {
    firmware/src/main.cpp:304 const unsigned long now = millis();
    firmware/src/main.cpp:361 case SystemState::FIRE:
    firmware/src/main.cpp:362 case SystemState::SUPPRESSING:

Đề xuất  Xác nhận giới hạn vận hành với người phụ trách thiết bị, kiểm thử lỗi bơm và chỉ báo latch bằng mô phỏng trước khi xem xét thay đổi.

Kiểm thử liên quan  NOT_FOUND

## F03 · P0 · Lấy mẫu 2 giây có thể bỏ sót lửa đủ 1 giây theo thời gian vật lý

Lửa chỉ được đọc ở tick 2 s. Hai lần đọc raw active thường cách 2 s để vượt confirm 1 s, xung >1 s vẫn có thể bị bỏ qua hoặc chỉ thấy ở một mẫu. Không có interrupt/latch xung trong mã ứng dụng.

Bằng chứng  `firmware/include/config.h:49`, `arduino/IotFireSystem_ArduinoIDE/config.h:49`, `firmware/include/config.h:55`, `arduino/IotFireSystem_ArduinoIDE/config.h:55`, `firmware/src/main.cpp:150–160`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:150–160`, `firmware/src/main.cpp:198–200`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:198–200`, `firmware/src/main.cpp:814–820`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:814–820`

    firmware/include/config.h:49 constexpr unsigned long FLAME_CONFIRM_MS = 1000;
    firmware/include/config.h:55 constexpr unsigned long SENSOR_INTERVAL_MS = 2000; // DHT22 nên đọc khoảng >= 2 giây/lần
    firmware/src/main.cpp:150 void updateFlameConfirmation(unsigned long now) {
    firmware/src/main.cpp:151 if (sensors.flameDetected) {
    firmware/src/main.cpp:198 sensors.flameDigital = digitalRead(FLAME_PIN);
    firmware/src/main.cpp:814 if (now - previousSensorAt >= SENSOR_INTERVAL_MS) {

Đề xuất  Mô phỏng pha bắt đầu và độ dài xung quanh lịch lấy mẫu, đo latency trong môi trường cô lập trước khi đặt hợp đồng phát hiện.

Kiểm thử liên quan  NOT_FOUND

## F04 · P0 · MQTT có đường đồng bộ nằm trước điều khiển an toàn

Reconnect gọi mqtt.connect và phục vụ mqtt.loop trước sampling. PubSubClient thực hiện Client::connect và chờ phản hồi; socketTimeout 1 giây không đặt deadline toàn bộ DNS/TCP/TLS. Khi block, đọc cảm biến, actuator và timer cut-off đều chậm theo vòng.

Bằng chứng  `firmware/src/main.cpp:566–597`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:566–597`, `firmware/src/main.cpp:787–819`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:787–819`, `firmware/.pio/libdeps/esp32dev/PubSubClient/src/PubSubClient.cpp:181–197`, `firmware/.pio/libdeps/esp32dev/PubSubClient/src/PubSubClient.cpp:255–266`

    firmware/src/main.cpp:566 void connectMqtt() {
    firmware/src/main.cpp:567 if (WiFi.status() != WL_CONNECTED || mqtt.connected()) return;
    firmware/src/main.cpp:787 mqtt.setServer(MQTT_HOST, MQTT_PORT);
    firmware/.pio/libdeps/esp32dev/PubSubClient/src/PubSubClient.cpp:181 boolean PubSubClient::connect(const char *id, const char *user, const char *pass, const char* willTopic, uint8_t willQos, boolean willRetain, const char* willMessage, boolean cleanSession) {
    firmware/.pio/libdeps/esp32dev/PubSubClient/src/PubSubClient.cpp:255 lastInActivity = lastOutActivity = millis();

Đề xuất  Xác minh độ trễ khi broker im lặng hoặc kết nối chậm bằng harness giả. Cô lập điều khiển thời gian khỏi I/O mạng là hạng mục nghiên cứu.

Kiểm thử liên quan  NOT_FOUND

## F05 · P0 · Cảnh báo sự kiện an toàn có thể mất khi offline hoặc publish fail

publishEvent return nếu mất MQTT hoặc không kiểm kết quả. lastPublished vẫn tiến. FIRE vẫn có thể xuất hiện qua telemetry sau nối lại nếu còn giữ, nhưng alert SQL và push loại FIRE được kích hoạt bởi event, không có đường khôi phục theo telemetry. Nếu FIRE kết thúc offline có thể mất toàn dấu vết từ xa.

Bằng chứng  `firmware/src/main.cpp:599–648`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:599–648`, `firmware/src/main.cpp:650–678`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:650–678`, `backend/Services/MqttBackgroundService.cs:219–255`, `backend/Services/MqttBackgroundService.cs:326–395`

    firmware/src/main.cpp:599 void publishEvent(const char* eventType, const char* severity, const char* message) {
    firmware/src/main.cpp:600 if (!mqtt.connected()) return;
    firmware/src/main.cpp:650 void publishTelemetry() {
    firmware/src/main.cpp:651 if (!mqtt.connected()) return;
    backend/Services/MqttBackgroundService.cs:219 var receivedAt = DateTime.UtcNow;
    backend/Services/MqttBackgroundService.cs:326 private async Task HandleEventAsync(string topicDeviceCode, string payload)
    backend/Services/MqttBackgroundService.cs:328 var dto = JsonSerializer.Deserialize<EventDto>(payload, JsonOptions);

Đề xuất  Đánh giá hàng đợi sự kiện bền với ID và cơ chế phân biệt replay, kiểm thử chuỗi mất mạng trong sự cố và nối lại bằng mô phỏng.

Kiểm thử liên quan  NOT_FOUND

## F06 · P1 · Timer HIGH_RISK có thể dùng lại từ sự cố đã reset

Khi FIRE từ tổ hợp, timer không xóa. FIRE/SUPPRESSING/POST_FIRE đều return trước nhánh reset timer. Sau POST_FIRE→NORMAL, nếu ngay tick tiếp tổ hợp mới đạt, giá trị timer cũ có thể cho FIRE ngay; đường FIRE theo lửa từ nhóm thường thì xóa timer, POST_FIRE tái lửa không xóa.

Bằng chứng  `firmware/src/main.cpp:219–278`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:219–278`

    firmware/src/main.cpp:219 void evaluateStateMachine() {
    firmware/src/main.cpp:220 const unsigned long now = millis();

Đề xuất  Mô phỏng cháy do tổ hợp, hết khói, reset rồi tổ hợp mới tại tick kế tiếp. Khi sửa cần xác định phạm vi tuổi timer theo sự cố.

Kiểm thử liên quan  NOT_FOUND

## F07 · P1 · Worker legacy từ chối smokeLevel CRITICAL của firmware

Validator Worker chấp nhận DANGER thay CRITICAL, webhook trả 400 cho packet khói critical. ASP.NET chấp nhận CRITICAL. Tác động chỉ phát sinh nếu tuyến Worker được sử dụng.

Bằng chứng  `firmware/src/main.cpp:662–667`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:662–667`, `backend/Services/MqttBackgroundService.cs:40–47`, `cloudflare/worker/src/validation.ts:3–23`, `cloudflare/worker/src/index.ts:53–62`

    firmware/src/main.cpp:662 doc["temperatureRate"] = sensors.temperatureRate;
    backend/Services/MqttBackgroundService.cs:40 private static readonly HashSet<string> ValidStates = new(StringComparer.Ordinal)
    backend/Services/MqttBackgroundService.cs:42 "NORMAL", "HOT", "WARNING", "HIGH_RISK", "FIRE", "SUPPRESSING", "POST_FIRE"
    cloudflare/worker/src/validation.ts:3 const DEVICE_ID = /^[A-Za-z0-9_-]{1,100}$/;
    cloudflare/worker/src/index.ts:53 export async function webhook(request: Request, env: Env, type: "telemetry" | "event" | "command-response"): Promise<Response> {
    cloudflare/worker/src/index.ts:54 const supplied = request.headers.get("X-EMQX-Webhook-Secret") ?? "";

Đề xuất  Nếu giữ tuyến Worker, dùng fixture schema được tạo từ firmware và test cả giá trị CRITICAL; xác minh môi trường nào còn dùng Worker.

Kiểm thử liên quan  MỘT_PHẦN · cloudflare/worker/test/validation.test.ts:6-19

## F08 · P1 · Controller ASP.NET có thể chặn sai hoặc đánh giá sai snapshot

DevicesController dùng LastSeen/State/Mode đã lưu. Gate 10 s bỏ thay đổi mode tại state ổn định và LastSeen có thể cũ trong khi SignalR vẫn ONLINE. Firmware vẫn xét guard trên snapshot cục bộ khi nhận lệnh.

Bằng chứng  `backend/Controllers/DevicesController.cs:83–115`, `backend/Services/MqttBackgroundService.cs:219–255`, `backend/Services/MqttBackgroundService.cs:278–292`, `backend/Services/TelemetryPersistenceGate.cs:34–59`

    backend/Controllers/DevicesController.cs:83 var device = await db.Devices.SingleOrDefaultAsync(x => x.DeviceCode == deviceCode, ct);
    backend/Services/MqttBackgroundService.cs:219 var receivedAt = DateTime.UtcNow;
    backend/Services/MqttBackgroundService.cs:278 if (!_persistenceGate.TryBeginPersistence(dto.DeviceId, dto.State, monotonicTimestamp, out var lease))
    backend/Services/TelemetryPersistenceGate.cs:34 var stateChanged = gate.LastObservedState is not null &&

Đề xuất  Kiểm tra mode đổi trong NORMAL và thời điểm rìa timeout. Nếu cải tiến, dùng snapshot runtime để precheck và giữ firmware có quyền quyết định cuối.

Kiểm thử liên quan  NOT_FOUND

## F09 · P1 · ACK có thể bị hiểu như relay hoặc còi đã đổi

FAN_ON tại POST_FIRE được ACK nhưng quạt OFF; PUMP_ON NORMAL bị latch vẫn ACK; reset request chưa chắc commit. UI ghi ACKNOWLEDGED là “Đã thực hiện”. Payload không có xác nhận kèm feedback phần cứng.

Bằng chứng  `firmware/src/main.cpp:315–325`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:315–325`, `firmware/src/main.cpp:370–379`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:370–379`, `firmware/src/main.cpp:416–421`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:416–421`, `firmware/src/main.cpp:451–479`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:451–479`, `firmware/src/main.cpp:529–541`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:529–541`, `frontend/src/app/pages/dashboard/dashboard.component.ts:422–436`, `frontend/src/app/pages/dashboard/dashboard.component.ts:872–877`

    firmware/src/main.cpp:315 switch (systemState) {
    firmware/src/main.cpp:370 case SystemState::POST_FIRE:
    firmware/src/main.cpp:371 fanOff();
    firmware/src/main.cpp:416 bool unsafeFanOnState() {
    firmware/src/main.cpp:417 return systemState == SystemState::FIRE ||
    firmware/src/main.cpp:451 if (strcmp(command, "FAN_ON") == 0) {
    firmware/src/main.cpp:529 if (strcmp(command, "RESET_ALARM") == 0) {
    frontend/src/app/pages/dashboard/dashboard.component.ts:422 this.subs.push(this.realtime.commandStatus$.subscribe(response => {

Đề xuất  Tách receipt/accepted/applied trong các bài test và đề xuất schema; hiển thị output từ telemetry và ghi rõ độ mới.

Kiểm thử liên quan  NOT_FOUND

## F10 · P1 · Manual request có thể sống qua chuỗi cảnh báo và tái áp dụng

setState không xóa request. PUMP_ON trước đó có thể tự chạy lại khi NORMAL/MANUAL sau reset hay khi quay từ HOT/WARNING. Latch cũng được xóa khi vào nhóm thường; manual request giữ qua mất mạng nhưng reset khi reboot.

Bằng chứng  `firmware/src/main.cpp:32–44`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:32–44`, `firmware/src/main.cpp:69–90`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:69–90`, `firmware/src/main.cpp:315–335`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:315–335`, `firmware/src/main.cpp:434–448`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:434–448`, `firmware/src/main.cpp:469–479`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:469–479`, `firmware/src/main.cpp:802–820`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:802–820`

    firmware/src/main.cpp:32 SensorSnapshot sensors;
    firmware/src/main.cpp:69 void setState(SystemState nextState) {
    firmware/src/main.cpp:70 if (nextState == systemState) return;
    firmware/src/main.cpp:315 switch (systemState) {
    firmware/src/main.cpp:434 if (strcmp(command, "SET_AUTO_MODE") == 0) {
    firmware/src/main.cpp:469 if (strcmp(command, "PUMP_ON") == 0) {
    firmware/src/main.cpp:802 void loop() {
    firmware/src/main.cpp:803 const unsigned long now = millis();

Đề xuất  Xác minh chính sách tuổi yêu cầu, tái kích hoạt và chuyển mode. Test qua từng state và reboot mô phỏng.

Kiểm thử liên quan  NOT_FOUND

## F11 · P1 · Safe sau cháy cho phép còn gas hoặc nhiệt cao

Safe chỉ là clear lửa >=3 s và AO>1300. Với AO 1301–2600 sau khói, gasDetected còn true; T cao hoặc DHT lỗi cũng không ngăn reset. RESET có thể tạo NORMAL rồi tick sau lại WARNING/HOT/FIRE theo các guard.

Bằng chứng  `firmware/src/main.cpp:185–196`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:185–196`, `firmware/src/main.cpp:212–216`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:212–216`, `firmware/src/main.cpp:245–257`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:245–257`, `firmware/src/main.cpp:529–541`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:529–541`, `firmware/include/config.h:40–50`, `arduino/IotFireSystem_ArduinoIDE/config.h:40–50`

    firmware/src/main.cpp:186 if (!sensors.gasDetected) {
    firmware/src/main.cpp:212 bool isEnvironmentSafeAfterFire() {
    firmware/src/main.cpp:213 const bool flameClearedLongEnough = !sensors.flameDetected &&
    firmware/src/main.cpp:246 if (systemState == SystemState::POST_FIRE) {
    firmware/src/main.cpp:529 if (strcmp(command, "RESET_ALARM") == 0) {
    firmware/include/config.h:40 constexpr int GAS_ON_THRESHOLD = 2000;

Đề xuất  Xác nhận tiêu chí reset nghiệp vụ và kiểm ranh giới AO/NaN/nhiệt/flag cùng lúc bằng simulator.

Kiểm thử liên quan  NOT_FOUND

## F12 · P1 · Lỗi cảm biến có thể không được báo trong state và chart

DHT invalid vô hiệu HIGH_RISK theo tốc độ và HOT, rate phát 0; tín hiệu stuck hoặc thiếu dây MQ-2/flame không có state chất lượng riêng. Nhánh raw/confirmed vẫn độc lập. Phục hồi DHT có thể tính rate qua khoảng bị lỗi.

Bằng chứng  `firmware/src/main.cpp:162–200`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:162–200`, `firmware/src/main.cpp:206–209`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:206–209`, `firmware/src/main.cpp:280–297`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:280–297`, `firmware/src/main.cpp:655–666`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:655–666`, `frontend/src/app/presentation/dashboard-view.ts:50–57`

    firmware/src/main.cpp:162 void updateTemperatureRate(unsigned long now) {
    firmware/src/main.cpp:163 if (!sensors.dhtOk) {
    firmware/src/main.cpp:206 bool isHighRiskCondition() {
    firmware/src/main.cpp:207 return sensors.smokeCritical &&
    firmware/src/main.cpp:281 if (sensors.gasDetected) {
    firmware/src/main.cpp:655 if (sensors.dhtOk) {
    frontend/src/app/presentation/dashboard-view.ts:50 export function metricValue(reading: Reading | null | undefined, metric: Metric): number | null {
    frontend/src/app/presentation/dashboard-view.ts:51 if (reading?.dhtOk === false && (metric === 'temperature' || metric === 'humidity' || metric === 'temperatureRate'))

Đề xuất  Định nghĩa quality mask và freshness từng kênh, thiết kế ca invalid/stuck/recovery, tránh hiểu rate=0 là nhiệt ổn khi dhtOk=false.

Kiểm thử liên quan  NOT_FOUND

## F13 · P1 · Web/APK có thể giữ pending nếu hụt response hoặc gán nhầm response

Sau 202, busy chỉ bỏ khi nhận CommandStatusChanged cho device hoặc HTTP error. Không so commandId hoặc lấy lại kết quả sau reconnect. Worker không timeout; backend ASP.NET sweep có thể trễ. Một response cũ hoặc từ phiên khác cùng device có thể kết thúc pending hiện tại.

Bằng chứng  `frontend/src/app/pages/dashboard/dashboard.component.ts:384–391`, `frontend/src/app/pages/dashboard/dashboard.component.ts:422–436`, `frontend/src/app/pages/dashboard/dashboard.component.ts:760–811`, `backend/Services/MqttBackgroundService.cs:76–99`, `backend/Services/MqttBackgroundService.cs:516–547`, `cloudflare/worker/src/index.ts:79–95`, `cloudflare/worker/src/index.ts:292–299`

    frontend/src/app/pages/dashboard/dashboard.component.ts:384 private bindRealtime(): void {
    frontend/src/app/pages/dashboard/dashboard.component.ts:385 this.subs.push(this.realtime.presentationConnection$.subscribe(status => this.transport = status));
    frontend/src/app/pages/dashboard/dashboard.component.ts:422 this.subs.push(this.realtime.commandStatus$.subscribe(response => {
    frontend/src/app/pages/dashboard/dashboard.component.ts:760 send(command: string): void {
    backend/Services/MqttBackgroundService.cs:76 protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    backend/Services/MqttBackgroundService.cs:516 private async Task MarkTimedOutCommandsAsync(CancellationToken ct)
    backend/Services/MqttBackgroundService.cs:518 var timeoutSeconds = int.TryParse(_config["CommandTimeoutSeconds"], out var s) ? s : 15;
    cloudflare/worker/src/index.ts:79 export async function handleCommandResponse(env: Env, response: CommandResponse): Promise<void> {

Đề xuất  Đối chiếu theo commandId, kiểm lỗi qua reconnect/devices switch và quy tắc kết quả cuối; thêm test nhận trễ/sai thứ tự.

Kiểm thử liên quan  MỘT_PHẦN · frontend/scripts/antam-ui-smoke.cjs:184-228,400-410

## F14 · P1 · Bộ đếm blink đỏ WARNING bị ngừng bởi override còi

WARNING với MANUAL override không cập nhật pha; LED đỏ dùng pha đó nên đứng ON hoặc OFF, kể cả khi còi bị tắt. Tick 2 s cũng khiến nhịp đổi pha 600 ms không đạt trên lịch danh định.

Bằng chứng  `firmware/src/main.cpp:339–352`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:339–352`, `firmware/src/main.cpp:814–820`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:814–820`, `firmware/include/config.h:55`, `arduino/IotFireSystem_ArduinoIDE/config.h:55`, `firmware/include/config.h:60`, `arduino/IotFireSystem_ArduinoIDE/config.h:60`

    firmware/src/main.cpp:339 case SystemState::WARNING:
    firmware/src/main.cpp:340 fanOff();
    firmware/src/main.cpp:814 if (now - previousSensorAt >= SENSOR_INTERVAL_MS) {
    firmware/include/config.h:55 constexpr unsigned long SENSOR_INTERVAL_MS = 2000; // DHT22 nên đọc khoảng >= 2 giây/lần
    firmware/include/config.h:60 constexpr unsigned long WARNING_BLINK_INTERVAL_MS = 600;

Đề xuất  Kiểm thử ma trận warning với override trước và sau lần đổi pha, phân biệt thời gian đổi pha với chu kỳ đầy đủ.

Kiểm thử liên quan  NOT_FOUND

## F15 · P1 · Push có thể nói bơm đang chạy khi output đã OFF

FIRE_SUPPRESSING message, một số nội dung FCM/UI giả định bơm đang chạy. Nếu FIRE đã latch bơm rồi mới thấy lửa thô, chuyển SUPPRESSING giữ latch nên thông điệp không phản ánh actuator flag.

Bằng chứng  `firmware/src/main.cpp:76–90`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:76–90`, `firmware/src/main.cpp:232–238`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:232–238`, `firmware/src/main.cpp:361–368`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:361–368`, `firmware/src/main.cpp:635–636`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:635–636`, `backend/Services/PushNotificationService.cs:28–32`, `frontend/src/app/pages/dashboard/dashboard.component.ts:917–928`

    firmware/src/main.cpp:76 if (systemState == SystemState::FIRE &&
    firmware/src/main.cpp:232 if (systemState == SystemState::FIRE) {
    firmware/src/main.cpp:361 case SystemState::FIRE:
    firmware/src/main.cpp:362 case SystemState::SUPPRESSING:
    firmware/src/main.cpp:635 case SystemState::SUPPRESSING:
    firmware/src/main.cpp:636 publishEvent("FIRE_SUPPRESSING", "CRITICAL", "Pump active, fan forced OFF");
    backend/Services/PushNotificationService.cs:28 ["WARNING"] = new("⚠️ Có dấu hiệu bất thường", "Hệ thống phát hiện khói hoặc khí bất thường.", "warning"),
    backend/Services/PushNotificationService.cs:29 ["HIGH_RISK"] = new("⚠️ Nguy cơ cháy cao", "Mức khói và nhiệt độ đang tăng nhanh. Vui lòng kiểm tra hệ thống.", "fire_critical"),

Đề xuất  Ràng buộc câu mô tả với telemetry actuator hoặc tách thông tin lệnh và output, kiểm thử event khi latch vẫn OFF.

Kiểm thử liên quan  NOT_FOUND

## F16 · P1 · Không có thứ tự nguồn hoặc khóa trạng thái terminal

Backend đóng dấu theo lúc nhận và không kiểm uptime/boot/sequence. Packet trễ có thể đảo state/current mode; duplicate có thể tạo reading/event/alert khác nhau. Response cho CommandId hợp lệ có thể ghi đè TIMEOUT hoặc kết quả trước, cả ASP.NET và Worker.

Bằng chứng  `backend/Services/MqttBackgroundService.cs:199–222`, `backend/Services/MqttBackgroundService.cs:278–313`, `backend/Services/MqttBackgroundService.cs:326–363`, `backend/Services/MqttBackgroundService.cs:398–446`, `cloudflare/worker/src/runtime.ts:17–31`, `cloudflare/worker/src/index.ts:79–94`

    backend/Services/MqttBackgroundService.cs:199 private async Task HandleTelemetryAsync(string topicDeviceCode, string payload)
    backend/Services/MqttBackgroundService.cs:201 var dto = JsonSerializer.Deserialize<TelemetryDto>(payload, JsonOptions);
    backend/Services/MqttBackgroundService.cs:278 if (!_persistenceGate.TryBeginPersistence(dto.DeviceId, dto.State, monotonicTimestamp, out var lease))
    backend/Services/MqttBackgroundService.cs:326 private async Task HandleEventAsync(string topicDeviceCode, string payload)
    backend/Services/MqttBackgroundService.cs:328 var dto = JsonSerializer.Deserialize<EventDto>(payload, JsonOptions);
    backend/Services/MqttBackgroundService.cs:398 private async Task HandleCommandResponseAsync(string topicDeviceCode, string payload)
    backend/Services/MqttBackgroundService.cs:400 var dto = JsonSerializer.Deserialize<CommandResponseDto>(payload, JsonOptions);
    cloudflare/worker/src/runtime.ts:17 ): TelemetryDecision {

Đề xuất  Thiết kế định danh sự kiện/boot/sequence và luật terminal. Thêm test duplicate, out-of-order, restart và late ACK.

Kiểm thử liên quan  NOT_FOUND

## F17 · P2 · Offline sweep phụ thuộc broker và dữ liệu DB

ASP.NET thử MQTT connect rồi mới sweep, và tìm DB ONLINE cộng runtime LastSeen. Nếu DB chưa lưu được dòng online hoặc môi trường/instance đổi thì trạng thái suy giảm khác với runtime; cộng delay/sweep jitter với ngưỡng 10 s.

Bằng chứng  `backend/Services/MqttBackgroundService.cs:76–102`, `backend/Services/MqttBackgroundService.cs:219–277`, `backend/Services/MqttBackgroundService.cs:449–489`

    backend/Services/MqttBackgroundService.cs:76 protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    backend/Services/MqttBackgroundService.cs:219 var receivedAt = DateTime.UtcNow;
    backend/Services/MqttBackgroundService.cs:449 private async Task MarkOfflineDevicesAsync(CancellationToken ct)
    backend/Services/MqttBackgroundService.cs:451 var timeoutSeconds = int.TryParse(_config["DeviceOfflineSeconds"], out var s) ? s : 10;

Đề xuất  Tách health các phân hệ khi đánh giá kiến trúc; test DB down, broker down và thiết bị ngừng gửi độc lập.

Kiểm thử liên quan  MỘT_PHẦN · AUDIT_GCP_REALTIME_2026-12-09.md:149-164

## F18 · P2 · Alert, toast, đã đọc và acknowledge có định danh khác nhau

ASP.NET phát AlertCreated cho mọi event, kể cả INFO không có alert DB. UI dùng eventId cho realtime/FCM và alert.id cho kết quả DB; OFFLINE toast do kết nối không có eventId. Đã đọc local không ghi ack server.

Bằng chứng  `backend/Services/MqttBackgroundService.cs:355–395`, `frontend/src/app/pages/dashboard/dashboard.component.ts:404–413`, `frontend/src/app/pages/dashboard/dashboard.component.ts:575–582`, `frontend/src/app/pages/dashboard/dashboard.component.ts:647–670`, `frontend/src/app/pages/dashboard/dashboard.component.ts:692–721`, `backend/Controllers/AlertsController.cs:36–50`

    backend/Services/MqttBackgroundService.cs:355 if (dto.Severity is "CRITICAL" or "HIGH" or "WARNING")
    frontend/src/app/pages/dashboard/dashboard.component.ts:404 this.subs.push(this.realtime.connection$.subscribe(connection => {
    frontend/src/app/pages/dashboard/dashboard.component.ts:575 loadAlerts(): void {
    frontend/src/app/pages/dashboard/dashboard.component.ts:647 private mapAlertToNotification(alert: any): NotificationItem {
    frontend/src/app/pages/dashboard/dashboard.component.ts:648 const activity = this.mapEventToActivity({
    frontend/src/app/pages/dashboard/dashboard.component.ts:692 markNotificationRead(item: NotificationItem): void {
    backend/Controllers/AlertsController.cs:36 [HttpPost("{id:long}/acknowledge")]
    backend/Controllers/AlertsController.cs:37 public async Task<IActionResult> Acknowledge(long id)

Đề xuất  Đối chiếu key chung hoặc ánh xạ event↔alert, phân biệt đã đọc cá nhân và xác nhận cảnh báo hệ thống.

Kiểm thử liên quan  MỘT_PHẦN · frontend/scripts/antam-ui-smoke.cjs:232-268,458-468

## F19 · P2 · Worker có thể mất broadcast khi DB lỗi

Runtime/lastPersisted tiến trước ghi DB, broadcast sau persist. Nếu DB lỗi, lần lưu kế tiếp có thể bị gate, device row và reading update cũng có thể lệch vì hai REST requests. Worker offline ghi runtime false trước external writes.

Bằng chứng  `cloudflare/worker/src/realtime.ts:28–43`, `cloudflare/worker/src/realtime.ts:63–78`, `cloudflare/worker/src/data.ts:33–57`, `cloudflare/worker/src/runtime.ts:18–31`

    cloudflare/worker/src/realtime.ts:28 async alarm(): Promise<void> {
    cloudflare/worker/src/realtime.ts:63 private async telemetry(payload: Telemetry): Promise<Response> {
    cloudflare/worker/src/realtime.ts:64 const now = Date.now();
    cloudflare/worker/src/data.ts:33 export async function persistTelemetry(env: Env, telemetry: Telemetry, receivedAt: string): Promise<void> {
    cloudflare/worker/src/data.ts:34 const db = new SupabaseRest(env);
    cloudflare/worker/src/runtime.ts:18 const becameOnline = previous === null || !previous.online;

Đề xuất  Thêm test DB failure với mock REST, đánh giá commit marker và đường broadcast độc lập nếu tiếp tục hỗ trợ Worker.

Kiểm thử liên quan  MỘT_PHẦN · cloudflare/worker/test/integration.test.ts:12-96

## F20 · P2 · Worker có khác biệt phản hồi timeout và giới hạn FCM

Không có sweep TIMEOUT cho command; scheduled chỉ retention. FCM chỉ chọn 25 token đầu và không phân trang, các thiết bị ngoài tập có thể không nhận thông báo trên tuyến legacy.

Bằng chứng  `cloudflare/worker/src/index.ts:127–157`, `cloudflare/worker/src/index.ts:292–299`, `cloudflare/worker/src/fcm.ts:65–82`

    cloudflare/worker/src/index.ts:127 async function sendCommand(request: Request, env: Env, principal: AuthPrincipal, deviceId: string, forcedCommand?: string): Promise<Response> {
    cloudflare/worker/src/index.ts:292 async scheduled(_controller, env): Promise<void> {
    cloudflare/worker/src/fcm.ts:65 export async function sendPush(env: Env, eventType: string, eventId: string): Promise<void> {
    cloudflare/worker/src/fcm.ts:66 const content = CONTENT[eventType];

Đề xuất  Nếu còn vận hành tuyến này, đối chiếu SLA xác nhận lệnh và phạm vi người nhận với ASP.NET.

Kiểm thử liên quan  NOT_FOUND

## F21 · P2 · Web/Android SignalR và Worker WebSocket không tương thích

Frontend kết nối /iotHub và đóng khung SignalR. Worker chỉ cung cấp /realtime WebSocket thô theo thiết bị. Đổi URL sang Worker mà không có adapter sẽ mất luồng realtime.

Bằng chứng  `frontend/src/environments/environment.ts:6–13`, `frontend/src/app/core/realtime.service.ts:41–53`, `cloudflare/worker/src/index.ts:272–275`, `cloudflare/worker/src/realtime.ts:55–61`, `cloudflare/worker/src/realtime.ts:81–85`

    frontend/src/environments/environment.ts:6 const isLocalWeb = !Capacitor.isNativePlatform() && localWebHosts.has(window.location.hostname);
    frontend/src/app/core/realtime.service.ts:41 private createConnection(): signalR.HubConnection {
    frontend/src/app/core/realtime.service.ts:42 const connection = new signalR.HubConnectionBuilder()
    cloudflare/worker/src/index.ts:272 if (url.pathname === "/realtime" && request.method === "GET") {
    cloudflare/worker/src/realtime.ts:55 private openWebSocket(request: Request): Response {
    cloudflare/worker/src/realtime.ts:56 if (request.headers.get("Upgrade")?.toLowerCase() !== "websocket") return new Response("Expected WebSocket", { status: 426 });
    cloudflare/worker/src/realtime.ts:81 private async broadcast(message: unknown): Promise<void> {
    cloudflare/worker/src/realtime.ts:82 const encoded = JSON.stringify(message);

Đề xuất  Giữ tuyến môi trường rõ ràng. Nếu hỗ trợ Worker, cần nghiệm thu riêng hợp đồng giao vận và quyền.

Kiểm thử liên quan  NOT_FOUND

## F22 · P2 · Chưa có bằng chứng kiểm thử tự động firmware hoặc native tích hợp

Hai firmware chứa sensor/state/actuators/commands chung file, dự án không có suite thực thi các nhánh đó. Test Android trong repo là mẫu, verifier và UI/Worker dùng dữ liệu fixture/state gán sẵn.

Bằng chứng  `firmware/src/main.cpp:138–554`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:138–554`, `firmware/platformio.ini:1–12`, `frontend/android/app/src/test/java/com/getcapacitor/myapp/ExampleUnitTest.java:10–18`, `frontend/android/app/src/androidTest/java/com/getcapacitor/myapp/ExampleInstrumentedTest.java:17–25`, `tools/IotFire.TelemetrySamplingVerifier/Program.cs:1–54`, `frontend/scripts/antam-ui-smoke.cjs:196–268`

    firmware/src/main.cpp:138 int readMQ2Average() {
    firmware/platformio.ini:1 [env:esp32dev]
    firmware/platformio.ini:2 platform = espressif32
    frontend/android/app/src/test/java/com/getcapacitor/myapp/ExampleUnitTest.java:12 public class ExampleUnitTest {
    frontend/android/app/src/test/java/com/getcapacitor/myapp/ExampleUnitTest.java:14 @Test
    frontend/android/app/src/androidTest/java/com/getcapacitor/myapp/ExampleInstrumentedTest.java:17 public class ExampleInstrumentedTest {
    frontend/android/app/src/androidTest/java/com/getcapacitor/myapp/ExampleInstrumentedTest.java:19 @Test
    tools/IotFire.TelemetrySamplingVerifier/Program.cs:1 using System.Diagnostics;

Đề xuất  Dùng baseline để dựng trace hồi quy của firmware với fake clock/pins, rồi kiểm một trace xuyên mô phỏng API/UI.

Kiểm thử liên quan  NOT_FOUND

## F23 · P2 · Cấu hình vận chuyển của hai build không đồng nhất từng byte

Hai tệp secrets.h ignored có nội dung khác nhau dù port/TLS giống. CA local giống byte. Phiên bản dependency Arduino/firmware trên flash chưa đủ bằng chứng để suy từ mã chạy tương đương ngoài application core.

Bằng chứng  `firmware/src/main.cpp:12–26`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:12–26`, `firmware/include/secrets.example.h:10–11`, `arduino/IotFireSystem_ArduinoIDE/secrets.example.h:10–11`, `firmware/platformio.ini:1–12`, `README.md:119–128`

    firmware/src/main.cpp:12 #include "config.h"
    firmware/include/secrets.example.h:10 #define MQTT_PORT 8883
    firmware/platformio.ini:1 [env:esp32dev]
    firmware/platformio.ini:2 platform = espressif32

Đề xuất  Ghi manifest cấu hình không chứa bí mật và provenance build cho cả hai lúc tạo binary.

Kiểm thử liên quan  NOT_FOUND

## F24 · P2 · Giá trị xác thực cục bộ cần kiểm soát

Tệp cấu hình build cục bộ chứa giá trị xác thực dạng literal và không theo dõi trong Git. MQTT callback còn log toàn payload lệnh ra Serial. Phạm vi ACL/hiệu lực của thông tin xác thực production chưa xác minh.

Bằng chứng  `.gitignore:1–5`, `firmware/src/main.cpp:12–15`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:12–15`, `firmware/src/main.cpp:546–554`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:546–554`, `README.md:129–156`

    firmware/src/main.cpp:12 #include "config.h"
    firmware/src/main.cpp:546 void mqttCallback(char* topic, byte* payload, unsigned int length) {
    firmware/src/main.cpp:547 String body;

Đề xuất  Giới hạn quyền truy cập tệp/log, kiểm tra hiệu lực và luân chuyển thông tin xác thực nếu cần. Chỉ báo cáo vị trí.

Kiểm thử liên quan  NOT_FOUND

## F25 · P2 · Web có thể gắn nhãn live cho mẫu cũ và suy FIRE từ event

telemetryLive không đo tuổi mẫu. Khi Hub live và DB còn status ONLINE, snapshot cũ có thể trông mới. FIRE_DETECTED gần nhất có thể ưu tiên hơn latest state không critical; createdAt thời điểm backend xử lý, không phải thời điểm device lấy mẫu.

Bằng chứng  `frontend/src/app/pages/dashboard/dashboard.component.ts:227–249`, `frontend/src/app/pages/dashboard/dashboard.component.ts:486–514`, `backend/Services/MqttBackgroundService.cs:367–381`, `backend/Models/Entities.cs:67–77`

    frontend/src/app/pages/dashboard/dashboard.component.ts:227 get telemetryLive(): boolean {
    frontend/src/app/pages/dashboard/dashboard.component.ts:486 reloadDevice(): void {
    backend/Services/MqttBackgroundService.cs:367 var realtimeEvent = new
    backend/Models/Entities.cs:67 public Device? Device { get; set; }
    backend/Models/Entities.cs:68 public string EventType { get; set; } = string.Empty;

Đề xuất  Xác minh nguồn chữ “hiện tại”, thêm tín hiệu tuổi mẫu và test event đến trễ trong một đề xuất riêng.

Kiểm thử liên quan  MỘT_PHẦN · frontend/scripts/antam-ui-smoke.cjs:232-268,458-468

## F26 · P3 · TEMP_DANGER tồn tại trong cấu hình và tài liệu nhưng không áp dụng

50 °C xuất hiện như điểm hiệu chỉnh, firmware không dùng macro trong đánh giá. Trạng thái nhiệt tuyệt đối chỉ HOT.

Bằng chứng  `firmware/include/config.h:44–47`, `arduino/IotFireSystem_ArduinoIDE/config.h:44–47`, `firmware/src/main.cpp:206–216`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:206–216`, `firmware/src/main.cpp:286–297`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:286–297`, `README.md:301–313`

    firmware/include/config.h:44 constexpr float TEMP_FAN_ON = 40.0f;
    firmware/src/main.cpp:206 bool isHighRiskCondition() {
    firmware/src/main.cpp:207 return sensors.smokeCritical &&
    firmware/src/main.cpp:287 if (sensors.dhtOk) {

Đề xuất  Ghi rõ đây là tham số chưa có đường chạy để tránh diễn giải 50 °C là ngưỡng FIRE.

Kiểm thử liên quan  NOT_FOUND

## F27 · P3 · Chỉ có pin cho hai LED và thiết bị hiện tại

README mô tả LED vàng, tắt khẩn và T/H warning như phần cần bổ sung hoặc đề cương. Source đang điều khiển relay, hai LED, buzzer và OLED, không có nhánh E-stop hay LED vàng.

Bằng chứng  `README.md:50–58`, `firmware/include/config.h:6–34`, `arduino/IotFireSystem_ArduinoIDE/config.h:6–34`, `firmware/src/main.cpp:303–391`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:303–391`, `firmware/src/main.cpp:749–772`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:749–772`

    firmware/include/config.h:6 #define MQ2_AO 34
    firmware/src/main.cpp:303 void applyActuators() {
    firmware/src/main.cpp:304 const unsigned long now = millis();
    firmware/src/main.cpp:749 void setup() {
    firmware/src/main.cpp:750 Serial.begin(115200);

Đề xuất  Tách phần đã triển khai khỏi mục dự kiến trong tài liệu kiểm thử và phần cứng.

Kiểm thử liên quan  NOT_FOUND

## F28 · P3 · Từ SUPPRESSING không có nhánh FIRE và FIRE có thể đi thẳng POST_FIRE

Mọi state enum đều tới được, nhưng comment setState loại SUPPRESSING khi reset bơm cho transition tới FIRE không có đường gọi hiện hành. FIRE không lửa raw vẫn có thể tới POST_FIRE trực tiếp. Client đọc đúng state nên không mặc định chuỗi linear.

Bằng chứng  `firmware/src/main.cpp:69–90`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:69–90`, `firmware/src/main.cpp:222–257`, `arduino/IotFireSystem_ArduinoIDE/IotFireSystem_ArduinoIDE.ino:222–257`, `README.md:80–109`

    firmware/src/main.cpp:69 void setState(SystemState nextState) {
    firmware/src/main.cpp:70 if (nextState == systemState) return;
    firmware/src/main.cpp:223 if (systemState == SystemState::SUPPRESSING) {

Đề xuất  Giữ sơ đồ và simulator theo thứ tự thực tế, ghi chú nhánh phòng vệ ở setState.

Kiểm thử liên quan  NOT_FOUND
