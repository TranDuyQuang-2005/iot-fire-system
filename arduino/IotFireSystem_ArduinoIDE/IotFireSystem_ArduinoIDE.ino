#include <Arduino.h>
#include <Wire.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <time.h>
#include <ArduinoJson.h>
#include <DHT.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SH110X.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <freertos/task.h>
#include "durable_store.h"

#include "config.h"
#include "types.h"
#include "secrets.h"
#include "mqtt_ca.h"
#include "wifi_connectivity.h"

// ============================================================
// HARDWARE OBJECTS
// ============================================================
DHT dht(DHT_PIN, DHT_TYPE);
Adafruit_SH1106G display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);
template <typename Transport>
class CooperativeMqttClient final : public Transport {
 public:
  int available() override {
    const int ready = Transport::available();
    // PubSubClient polls for CONNACK. A one-tick block also lets IDLE0 run.
    if (ready <= 0) vTaskDelay(1);
    return ready;
  }
};

CooperativeMqttClient<WiFiClient> wifiClient;
CooperativeMqttClient<WiFiClientSecure> secureWifiClient;
Client& mqttNetworkClient = MQTT_USE_TLS
    ? static_cast<Client&>(secureWifiClient)
    : static_cast<Client&>(wifiClient);
PubSubClient mqtt(mqttNetworkClient);
antam::WifiConnectivity wifiConnectivity;

// ============================================================
// RUNTIME STATE
// ============================================================
SensorSnapshot sensors;
ActuatorState actuators;
SystemState systemState = SystemState::NORMAL;
SystemState previousState = SystemState::NORMAL;
SystemMode systemMode = SystemMode::AUTO;

bool oledOk = false;
bool manualFanRequest = false;
bool manualPumpRequest = false;
bool manualBuzzerRequest = false;
bool manualBuzzerOverride = false;
bool resetRequested = false;
bool pumpClockRunning = false;
bool hasDhtSample = false;
bool temperatureRateValid = false;
unsigned long lastDhtSampleAt = 0;
unsigned long lastFlameReadAt = 0;
unsigned long lastLocalTickAt = 0;
bool localTickStarted = false;
const char* pumpLimitReason = nullptr;

bool pumpSafetyLatchedOff = false;

unsigned long stateEnteredAt = 0;
unsigned long pumpStartedAt = 0;
unsigned long flameFirstDetectedAt = 0;
unsigned long flameClearStartedAt = 0;
unsigned long highRiskStartedAt = 0;
unsigned long previousSensorAt = 0;

unsigned long previousSerialAt = 0;
unsigned long previousOledAt = 0;
unsigned long previousGreenBlinkAt = 0;
unsigned long previousWarningBlinkAt = 0;

bool greenBlinkState = false;
bool warningBlinkState = false;
bool tlsClockSyncRequested = false;
bool tlsConfigurationErrorLogged = false;

// Only loop() touches the rule engine and GPIO. Only networkTask() touches the network stack.
struct WireFrame {
  char payload[960];
};
struct AlarmEvent {
  char id[96];
  const char* type;
  const char* severity;
  const char* message;
  SystemState state;
  uint32_t uptimeMs;
  int64_t unixSeconds;
  bool pumpOn;
  bool pumpLimited;
  uint32_t disconnectGeneration;
};
struct InboundCommand {
  char payload[512];
};
struct TransportStatus {
  bool ready;
  int rssi;
  uint32_t disconnectGeneration;
};
constexpr unsigned long LOCAL_TICK_MS = 20;
constexpr unsigned long SENSOR_FRESHNESS_MS = SENSOR_INTERVAL_MS * 2;
constexpr unsigned long EVENT_RETRY_MS = 2000;
constexpr size_t EVENT_QUEUE_CAPACITY = 32;
QueueHandle_t commandQueue = nullptr;
QueueHandle_t responseQueue = nullptr;
QueueHandle_t telemetryQueue = nullptr;
QueueHandle_t eventQueue = nullptr;
QueueHandle_t networkStatusQueue = nullptr;
QueueHandle_t committedEventQueue = nullptr;
QueueHandle_t committedAckQueue = nullptr;
QueueHandle_t storageHealthQueue = nullptr;
QueueHandle_t pumpFenceQueue = nullptr;
DurableStore durableStore;
StorageHealth localStorage{};
bool storageInitialized = false;
bool pumpFenceWanted = false;
uint32_t pumpFenceRevision = 0;
struct FenceRequest { bool armed; uint32_t revision; };
uint32_t committedFenceRevision = 0;
bool restoredIncidentEvent = false;
void requestPumpFence(bool armed) {
  if (!pumpFenceQueue || pumpFenceWanted == armed) return;
  pumpFenceWanted = armed;
  FenceRequest request{armed, ++pumpFenceRevision};
  xQueueOverwrite(pumpFenceQueue, &request);
}
bool pumpRebootHold = false;
bool storageTaskReady = false;
bool storageBacklog = false;
bool pendingManualPump = false;
char pendingPumpId[64]{};
struct EventReceipt { char id[96]; };
struct StoredEvent { DurableAlarm record; bool recovered; };

bool transportReady = false;
uint32_t droppedEvents = 0;
uint32_t eventSequence = 0;
uint32_t telemetrySequence = 0;
char bootId[17]{};
int64_t bootStartedAtUnix = 0;
char acknowledgedEvent[96]{};
char attemptedEvent[96]{};
unsigned long lastEventAttemptAt = 0;
uint32_t disconnectGeneration = 0;
TransportStatus transportStatus{};
char pendingResetId[64]{};
int64_t pendingResetExpiry = 0;
char lastCommandId[8][64]{};
const char* lastCommandResult[8]{};
const char* lastCommandReason[8]{};
size_t commandCacheIndex = 0;

void publishEvent(const char* eventType, const char* severity, const char* message);
void serviceFlame(bool evaluate);
void collectTelemetry();
void serviceNetwork();
void networkTask(void*);
void storageTask(void*);
void serviceStorage();
void readStorageStatus();
const char* resetBlockedReason();


float previousTemperature = NAN;
unsigned long previousTemperatureAt = 0;

// ============================================================
// HELPERS
// ============================================================
void setState(SystemState nextState) {
  if (nextState == systemState) return;
  previousState = systemState;
  systemState = nextState;
  stateEnteredAt = millis();

  if (previousState == SystemState::WARNING || previousState == SystemState::HIGH_RISK ||
      previousState == SystemState::FIRE || previousState == SystemState::SUPPRESSING ||
      previousState == SystemState::POST_FIRE ||
      nextState == SystemState::WARNING || nextState == SystemState::HIGH_RISK ||
      nextState == SystemState::FIRE || nextState == SystemState::SUPPRESSING ||
      nextState == SystemState::POST_FIRE) {
    manualFanRequest = false;
    manualPumpRequest = false;
    manualBuzzerRequest = false;
    manualBuzzerOverride = false;
  }

  if (nextState != SystemState::HIGH_RISK) highRiskStartedAt = 0;

  // Renew an incident's latch separately from the physical output's continuous runtime.
  if ((nextState == SystemState::FIRE && previousState != SystemState::SUPPRESSING) ||
      nextState == SystemState::NORMAL || nextState == SystemState::HOT ||
      nextState == SystemState::WARNING || nextState == SystemState::HIGH_RISK) {
    if (!pumpRebootHold) {
      pumpSafetyLatchedOff = false;
      pumpLimitReason = nullptr;
    }
  }

  Serial.printf("[STATE] %s -> %s\n", stateToString(previousState), stateToString(systemState));
}

void fanOn() {
  digitalWrite(QUAT, RELAY_ON);
  actuators.fanOn = true;
}

void fanOff() {
  digitalWrite(QUAT, RELAY_OFF);
  actuators.fanOn = false;
}

void pumpOn() {
  requestPumpFence(true);
  if (!storageInitialized || !localStorage.pumpArmed || pumpRebootHold ||
      localStorage.pumpRevision != pumpFenceRevision) return;
  if (!actuators.pumpOn) {
    pumpStartedAt = millis();
    pumpClockRunning = true;
  }
  digitalWrite(BOM, RELAY_ON);
  actuators.pumpOn = true;
}

void pumpOff() {
  digitalWrite(BOM, RELAY_OFF);
  actuators.pumpOn = false;
  pumpClockRunning = false;
}

void buzzerOn() {
  digitalWrite(BUZZER_PIN, BUZZER_OUTPUT_ON);
  actuators.buzzerOn = true;
}

void buzzerOff() {
  digitalWrite(BUZZER_PIN, BUZZER_OUTPUT_OFF);
  actuators.buzzerOn = false;
}

void redLed(bool on) {
  digitalWrite(LED_RED, on ? HIGH : LOW);
  actuators.redLedOn = on;
}

void greenLed(bool on) {
  digitalWrite(LED_GREEN, on ? HIGH : LOW);
  actuators.greenLedOn = on;
}

int readMQ2Average() {
  long total = 0;
  for (int i = 0; i < 10; i++) {
    total += analogRead(MQ2_AO);
    delay(5);
    serviceFlame(true);
  }
  return static_cast<int>(total / 10);
}

// ============================================================
// SENSOR PROCESSING
// ============================================================
void updateFlameConfirmation(unsigned long now) {
  if (sensors.flameDetected) {
    flameClearStartedAt = 0;
    if (flameFirstDetectedAt == 0) flameFirstDetectedAt = now;
    sensors.flameConfirmed = (now - flameFirstDetectedAt >= FLAME_CONFIRM_MS);
  } else {
    flameFirstDetectedAt = 0;
    sensors.flameConfirmed = false;
    if (flameClearStartedAt == 0) flameClearStartedAt = now;
  }
}

void updateTemperatureRate(unsigned long now) {
  temperatureRateValid = false;
  if (!sensors.dhtOk) {
    sensors.temperatureRate = NAN;
    previousTemperature = NAN;
    return;
  }
  sensors.temperatureRate = NAN;

  if (isfinite(previousTemperature) && now != previousTemperatureAt) {
    float seconds = (now - previousTemperatureAt) / 1000.0f;
    if (seconds > 0.0f) {
      sensors.temperatureRate = (sensors.temperature - previousTemperature) / seconds;
      temperatureRateValid = isfinite(sensors.temperatureRate);
    }
  }

  previousTemperature = sensors.temperature;
  previousTemperatureAt = now;
}

void readSensors() {
  const unsigned long now = millis();

  sensors.mq2Analog = readMQ2Average();
  sensors.mq2Digital = digitalRead(MQ2_DO);

  // Hysteresis đúng theo dữ liệu bạn đã test: AO càng thấp => gas/khói càng mạnh.
  if (!sensors.gasDetected) {
    if (sensors.mq2Analog < GAS_ON_THRESHOLD) sensors.gasDetected = true;
  } else {
    if (sensors.mq2Analog > GAS_OFF_THRESHOLD) sensors.gasDetected = false;
  }
  sensors.smokeCritical = sensors.mq2Analog <= SMOKE_CRITICAL_THRESHOLD;

  sensors.temperature = dht.readTemperature();
  sensors.humidity = dht.readHumidity();
  hasDhtSample = true;
  lastDhtSampleAt = now;
  sensors.dhtOk = isfinite(sensors.temperature) && isfinite(sensors.humidity) &&
                  sensors.humidity >= 0.0f && sensors.humidity <= 100.0f;
  updateTemperatureRate(now);

  serviceFlame(false);
}

// ============================================================
// STATE MACHINE
// ============================================================
bool isHighRiskCondition() {
  return sensors.smokeCritical &&
         sensors.dhtOk && temperatureRateValid &&
         sensors.temperatureRate >= TEMP_RATE_HIGH;
}

bool isEnvironmentSafeAfterFire() {
  const bool flameClearedLongEnough = !sensors.flameDetected &&
                                      flameClearStartedAt > 0 &&
                                      (millis() - flameClearStartedAt >= FLAME_CLEAR_MS);
  return flameClearedLongEnough && !sensors.smokeCritical;
}

bool canResetAfterFire() {
  return hasDhtSample && millis() - lastDhtSampleAt <= SENSOR_FRESHNESS_MS &&
         sensors.dhtOk && !sensors.gasDetected && isEnvironmentSafeAfterFire();
}

const char* resetBlockedReason() {
  if (sensors.flameDetected || sensors.flameConfirmed) return "RESET_FLAME_ACTIVE";
  if (sensors.smokeCritical || sensors.gasDetected) return "RESET_SMOKE_OR_GAS";
  if (!sensors.dhtOk || !hasDhtSample) return "RESET_DHT_INVALID";
  if (millis() - lastDhtSampleAt > SENSOR_FRESHNESS_MS) return "RESET_DHT_STALE";
  return "RESET_WAIT_FLAME_CLEAR";
}

void evaluateStateMachine(bool freshEnvironmentalSample = true) {
  const unsigned long now = millis();

  // 1) Đang xử lý cháy: giữ state và chỉ rời khi lửa đã mất ổn định.
  if (systemState == SystemState::SUPPRESSING) {
    if (sensors.flameConfirmed || sensors.flameDetected) return;
    if (freshEnvironmentalSample && isEnvironmentSafeAfterFire()) {
      setState(SystemState::POST_FIRE);
    }
    return;
  }

  // 2) FIRE vừa được xác nhận.
  if (systemState == SystemState::FIRE) {
    if (sensors.flameConfirmed || sensors.flameDetected) {
      if (now - stateEnteredAt >= FIRE_TO_SUPPRESSING_MS) {
        setState(SystemState::SUPPRESSING);
      }
      return;
    }
    if (freshEnvironmentalSample && isEnvironmentSafeAfterFire()) {
      setState(SystemState::POST_FIRE);
    }
    return;
  }

  // 3) POST_FIRE chỉ quay về NORMAL khi có RESET và môi trường đã an toàn.
  if (systemState == SystemState::POST_FIRE) {
    if (sensors.flameConfirmed) {
      resetRequested = false;
      setState(SystemState::FIRE);
      return;
    }
    if (resetRequested && freshEnvironmentalSample) {
      resetRequested = false;
      if (canResetAfterFire()) {
        pumpRebootHold = false;
        setState(SystemState::NORMAL);
      }
    }
    return;
  }

  // 4) Nhánh 1 của đề cương: FlameConfirmed => FIRE ngay,
  // KHÔNG bắt buộc MQ-2 hoặc nhiệt độ phải đồng thời kích hoạt.
  if (sensors.flameConfirmed) {
    highRiskStartedAt = 0;
    setState(SystemState::FIRE);
    return;
  }

  // 5) Nhánh 2: khói rất cao + nhiệt độ tăng nhanh.
  if (isHighRiskCondition()) {
    if (highRiskStartedAt == 0) highRiskStartedAt = now;

    if (now - highRiskStartedAt >= HIGH_RISK_CONFIRM_MS) {
      setState(SystemState::FIRE);
    } else {
      setState(SystemState::HIGH_RISK);
    }
    return;
  }
  highRiskStartedAt = 0;

  // 6) Khói bất thường => WARNING và bắt buộc FAN OFF.
  if (sensors.gasDetected) {
    setState(SystemState::WARNING);
    return;
  }

  // 7) Nóng nhưng không có dấu hiệu cháy => HOT với hysteresis.
  if (sensors.dhtOk) {
    if (systemState == SystemState::HOT && sensors.temperature > TEMP_FAN_OFF) {
      return; // giữ HOT cho đến khi <= TEMP_FAN_OFF
    }
    if (sensors.temperature >= TEMP_FAN_ON) {
      setState(SystemState::HOT);
      return;
    }
  }

  setState(SystemState::NORMAL);
}

// ============================================================
// ACTUATOR CONTROLLER
// ============================================================
void applyActuators(bool stepPostFirePhase = true) {
  const unsigned long now = millis();

  // Giới hạn runtime bơm cho MÔ HÌNH THỬ NGHIỆM.
  // Một khi đạt giới hạn, bơm bị latch OFF cho đến khi chuỗi FIRE kết thúc/reset.
  if (actuators.pumpOn && pumpClockRunning &&
      now - pumpStartedAt >= PUMP_MAX_RUNTIME_MS) {
    pumpSafetyLatchedOff = true;
    pumpLimitReason = "PUMP_MAX_RUNTIME";
    manualPumpRequest = false;
    pumpOff();
    publishEvent("PUMP_RUNTIME_LIMIT", "WARNING", "Pump output reached its runtime limit");
    Serial.println("[SAFETY] PUMP_MAX_RUNTIME reached -> PUMP forced OFF");
  }

  switch (systemState) {
    case SystemState::NORMAL:
      if (systemMode == SystemMode::MANUAL) {
        manualFanRequest ? fanOn() : fanOff();
        if (manualPumpRequest && !pumpSafetyLatchedOff) pumpOn(); else pumpOff();
      } else {
        fanOff();
        pumpOff();
      }
      if (systemMode == SystemMode::MANUAL && manualBuzzerOverride && manualBuzzerRequest) buzzerOn();
      else buzzerOff();
      redLed(false);
      break;

    case SystemState::HOT:
      // AUTO: bật quạt. MANUAL vẫn có thể tắt quạt vì đây không phải trạng thái cháy.
      if (systemMode == SystemMode::AUTO || manualFanRequest) fanOn();
      else fanOff();
      pumpOff();
      if (systemMode == SystemMode::MANUAL && manualBuzzerOverride && manualBuzzerRequest) buzzerOn();
      else buzzerOff();
      redLed(false);
      break;

    case SystemState::WARNING:
      fanOff();
      pumpOff();
      if (now - previousWarningBlinkAt >= WARNING_BLINK_INTERVAL_MS) {
        previousWarningBlinkAt = now;
        warningBlinkState = !warningBlinkState;
      }
      if (systemMode == SystemMode::MANUAL && manualBuzzerOverride) {
        manualBuzzerRequest ? buzzerOn() : buzzerOff();
      } else {
        warningBlinkState ? buzzerOn() : buzzerOff();
      }
      redLed(warningBlinkState);
      break;

    case SystemState::HIGH_RISK:
      fanOff();
      pumpOff();
      buzzerOn();
      redLed(true);
      break;

    case SystemState::FIRE:
    case SystemState::SUPPRESSING:
      // Safety rule: FIRE/HIGH priority > manual command.
      fanOff();
      if (!pumpSafetyLatchedOff) pumpOn(); else pumpOff();
      buzzerOn();
      redLed(true);
      break;

    case SystemState::POST_FIRE:
      fanOff();
      pumpOff();
      if (stepPostFirePhase && now - previousWarningBlinkAt >= WARNING_BLINK_INTERVAL_MS) {
        previousWarningBlinkAt = now;
        warningBlinkState = !warningBlinkState;
      }
      warningBlinkState ? buzzerOn() : buzzerOff();
      redLed(true);
      break;
  }

  // LED xanh: nháy 2 giây khi NORMAL/HOT, tắt trong trạng thái cảnh báo/cháy.
  if (systemState == SystemState::NORMAL || systemState == SystemState::HOT) {
    if (now - previousGreenBlinkAt >= GREEN_BLINK_INTERVAL_MS) {
      previousGreenBlinkAt = now;
      greenBlinkState = !greenBlinkState;
    }
    greenLed(greenBlinkState);
  } else {
    greenLed(false);
  }
}

// ============================================================
// MQTT
// ============================================================
void publishCommandResponse(const char* commandId, const char* command,
                            const char* status, const char* reason = nullptr) {
  if (!responseQueue) return;
  StaticJsonDocument<384> doc;
  doc["deviceId"] = DEVICE_ID;
  doc["commandId"] = commandId;
  doc["command"] = command;
  doc["status"] = status;
  if (reason) doc["reason"] = reason;
  WireFrame frame{};
  serializeJson(doc, frame.payload, sizeof(frame.payload));
  xQueueSend(responseQueue, &frame, 0);
}

bool unsafeFanOnState() {
  return systemState == SystemState::FIRE ||
         systemState == SystemState::SUPPRESSING ||
         systemState == SystemState::HIGH_RISK ||
         systemState == SystemState::WARNING ||
         systemState == SystemState::POST_FIRE;
}

void finishCommand(const char* id, const char* command, const char* result, const char* reason = nullptr) {
  if (*id) {
    snprintf(lastCommandId[commandCacheIndex], sizeof(lastCommandId[0]), "%s", id);
    lastCommandResult[commandCacheIndex] = result;
    lastCommandReason[commandCacheIndex] = reason;
    commandCacheIndex = (commandCacheIndex + 1) % 8;
  }
  publishCommandResponse(id, command, result, reason);
}

void handleCommand(const String& body) {
  StaticJsonDocument<512> doc;
  if (deserializeJson(doc, body.c_str())) {
    publishCommandResponse("", "", "REJECTED", "INVALID_JSON");
    return;
  }
  const char* id = doc["commandId"] | "";
  const char* command = doc["command"] | "";
  if (!*id || strlen(id) >= sizeof(lastCommandId[0])) {
    publishCommandResponse("", command, "REJECTED", "INVALID_COMMAND_ID");
    return;
  }
  for (size_t i = 0; i < 8; ++i) {
    if (strcmp(id, lastCommandId[i]) == 0) {
      publishCommandResponse(id, command, lastCommandResult[i], lastCommandReason[i]);
      return;
    }
  }

  const char* targetBoot = doc["bootId"] | "";
  const int64_t expiresAt = doc["expiresAt"] | int64_t(0);
  const int64_t now = time(nullptr);
  if ((*targetBoot && strcmp(targetBoot, bootId) != 0) ||
      (expiresAt > 0 && now >= 1700000000 && now >= expiresAt)) {
    finishCommand(id, command, "REJECTED", "COMMAND_EXPIRED");
    return;
  }

  const char* reason = nullptr;
  const bool fanOnCommand = strcmp(command, "FAN_ON") == 0;
  const bool fanOffCommand = strcmp(command, "FAN_OFF") == 0;
  const bool pumpOnCommand = strcmp(command, "PUMP_ON") == 0;
  const bool pumpOffCommand = strcmp(command, "PUMP_OFF") == 0;
  const bool buzzerOnCommand = strcmp(command, "BUZZER_ON") == 0;
  const bool buzzerOffCommand = strcmp(command, "BUZZER_OFF") == 0;
  if (strcmp(command, "SET_AUTO_MODE") == 0) {
    systemMode = SystemMode::AUTO;
    manualFanRequest = manualPumpRequest = manualBuzzerRequest = manualBuzzerOverride = false;
  } else if (strcmp(command, "SET_MANUAL_MODE") == 0) {
    systemMode = SystemMode::MANUAL;
    manualBuzzerOverride = false;
  } else if (fanOnCommand || fanOffCommand) {
    if (fanOnCommand && unsafeFanOnState()) reason = "FAN_ON_NOT_ALLOWED_DURING_SAFETY_STATE";
    else {
      systemMode = SystemMode::MANUAL;
      manualFanRequest = fanOnCommand;
    }
  } else if (pumpOnCommand || pumpOffCommand) {
    if (pumpOnCommand && systemState != SystemState::NORMAL) reason = "PUMP_ON_ONLY_ALLOWED_IN_NORMAL";
    else if (pumpOnCommand && pumpSafetyLatchedOff) reason = pumpLimitReason;
    else if (pumpOnCommand && (!storageInitialized || localStorage.fault)) reason = "PUMP_STORAGE_UNAVAILABLE";
    else if (pumpOnCommand && *pendingPumpId) {
      if (strcmp(pendingPumpId, id) == 0) return;
      reason = "PUMP_ALREADY_PENDING";
    }
    else if (pumpOffCommand && (systemState == SystemState::FIRE || systemState == SystemState::SUPPRESSING))
      reason = "PUMP_OFF_NOT_ALLOWED_DURING_FIRE";
    else {
      systemMode = SystemMode::MANUAL;
      manualPumpRequest = pumpOnCommand;
    }
  } else if (buzzerOnCommand || buzzerOffCommand) {
    if (systemMode != SystemMode::MANUAL) reason = "BUZZER_MANUAL_MODE_REQUIRED";
    else if (buzzerOffCommand && systemState == SystemState::POST_FIRE) reason = "BUZZER_OFF_NOT_ALLOWED_DURING_POST_FIRE";
    else if (buzzerOffCommand && (systemState == SystemState::HIGH_RISK ||
             systemState == SystemState::FIRE || systemState == SystemState::SUPPRESSING))
      reason = "BUZZER_OFF_NOT_ALLOWED_DURING_SAFETY_STATE";
    else if (buzzerOnCommand && systemState == SystemState::POST_FIRE)
      reason = "BUZZER_ON_NOT_ALLOWED_DURING_POST_FIRE";
    else {
      manualBuzzerRequest = buzzerOnCommand;
      manualBuzzerOverride = true;
    }
  } else if (strcmp(command, "RESET_ALARM") == 0) {
    if (!(doc["verifiedOnSite"] | false) || !*targetBoot || expiresAt <= 0)
      reason = "RESET_VERIFICATION_REQUIRED";
    else if (now < 1700000000) reason = "RESET_CLOCK_UNAVAILABLE";
    else if (systemState != SystemState::POST_FIRE) reason = "RESET_ONLY_ALLOWED_IN_POST_FIRE";
    else if (!canResetAfterFire()) reason = resetBlockedReason();
    else if (*pendingResetId) {
      if (strcmp(pendingResetId, id) == 0) return;
      reason = "RESET_ALREADY_PENDING";
    } else {
      snprintf(pendingResetId, sizeof(pendingResetId), "%s", id);
      pendingResetExpiry = expiresAt;
      resetRequested = true;
      return; // Finish only after the next environmental sample and actuator pass.
    }
  } else {
    reason = "UNKNOWN_COMMAND";
  }
  if (!reason) {
    applyActuators(false);
    if (pumpOnCommand && !actuators.pumpOn && !pumpSafetyLatchedOff) {
      snprintf(pendingPumpId, sizeof(pendingPumpId), "%s", id);
      pendingManualPump = true;
      return;
    }
    if ((pumpOnCommand && !actuators.pumpOn) || (fanOnCommand && !actuators.fanOn) ||
        (buzzerOnCommand && !actuators.buzzerOn)) {
      reason = pumpLimitReason ? pumpLimitReason : "SAFETY_OUTPUT_LOCKED";
    }
  }
  finishCommand(id, command, reason ? "REJECTED" : "APPLIED", reason);
}

void mqttCallback(char* topic, byte* payload, unsigned int length) {
  if (strcmp(topic, MQTT_EVENT_ACK_TOPIC) == 0) {
    if (!length || length >= sizeof(acknowledgedEvent) || memchr(payload, '\0', length)) return;
    if (strlen(DEVICE_ID) >= length || memcmp(payload, DEVICE_ID, strlen(DEVICE_ID)) != 0 ||
        payload[strlen(DEVICE_ID)] != ':') return;
    memcpy(acknowledgedEvent, payload, length);
    acknowledgedEvent[length] = '\0';
    return;
  }
  if (strcmp(topic, MQTT_COMMAND_TOPIC) != 0 || length >= sizeof(InboundCommand::payload)) return;
  InboundCommand command{};
  memcpy(command.payload, payload, length);
  xQueueSend(commandQueue, &command, 0);
}

void connectMqtt() {
  if (WiFi.status() != WL_CONNECTED || mqtt.connected()) return;

  if (!tlsClockSyncRequested) {
    configTime(0, 0, "pool.ntp.org", "time.nist.gov");
    tlsClockSyncRequested = true;
  }
  if (MQTT_USE_TLS) {
    if (strlen(MQTT_ROOT_CA) == 0) {
      if (!tlsConfigurationErrorLogged) {
        Serial.println("[MQTT] TLS enabled but MQTT_ROOT_CA is empty");
        tlsConfigurationErrorLogged = true;
      }
      return;
    }

    // X.509 certificate validation needs a valid clock. Start NTP without
    // blocking the local fire-safety loop and retry MQTT on the next cycle.
    if (time(nullptr) < 1700000000) {
      if (!tlsClockSyncRequested) {
        configTime(0, 0, "pool.ntp.org", "time.nist.gov");
        tlsClockSyncRequested = true;
        Serial.println("[MQTT] Waiting for NTP time before TLS connection");
      }
      return;
    }
  }

  String clientId = String(DEVICE_ID) + "-" + String((uint32_t)ESP.getEfuseMac(), HEX);
  if (mqtt.connect(clientId.c_str(), MQTT_USERNAME, MQTT_PASSWORD)) {
    Serial.println("[MQTT] Connected");
    mqtt.subscribe(MQTT_COMMAND_TOPIC);
    mqtt.subscribe(MQTT_EVENT_ACK_TOPIC);
  } else {
    Serial.printf("[MQTT] Connect failed rc=%d\n", mqtt.state());
  }
}

void publishEvent(const char* eventType, const char* severity, const char* message) {
  AlarmEvent event{};
  snprintf(event.id, sizeof(event.id), "%s:%s:%lu", DEVICE_ID, bootId,
           static_cast<unsigned long>(++eventSequence));
  event.type = eventType;
  event.severity = severity;
  event.message = message;
  event.state = systemState;
  event.uptimeMs = millis();
  const int64_t wallTime = time(nullptr);
  event.unixSeconds = wallTime >= 1700000000 ? wallTime : 0;
  event.pumpOn = actuators.pumpOn;
  event.pumpLimited = pumpSafetyLatchedOff;
  event.disconnectGeneration = restoredIncidentEvent ? UINT32_MAX : transportStatus.disconnectGeneration;
  restoredIncidentEvent = false;
  if (!eventQueue || xQueueSend(eventQueue, &event, 0) != pdPASS) ++droppedEvents;
}

bool publishFrame(const char* topic, const WireFrame& frame) {
  return mqtt.publish(topic, reinterpret_cast<const uint8_t*>(frame.payload), strlen(frame.payload));
}

// Persist only stable event kinds. Their labels are reconstructed on reload.
struct EventKind { const char* type; const char* severity; const char* message; };
const EventKind eventKinds[] = {
  {"SMOKE_WARNING","WARNING","Smoke/gas threshold exceeded"},
  {"HIGH_RISK","HIGH","Critical smoke + rapid temperature rise"},
  {"FIRE_DETECTED","CRITICAL","Fire condition confirmed"},
  {"FIRE_SUPPRESSING","CRITICAL","Fire suppression state, fan forced OFF"},
  {"FIRE_CLEARED","INFO","Flame cleared; waiting for reset"},
  {"HIGH_TEMPERATURE","WARNING","High temperature detected"},
  {"PUMP_RUNTIME_LIMIT","WARNING","Pump output reached its runtime limit"},
};
constexpr size_t eventKindCount = sizeof(eventKinds) / sizeof(eventKinds[0]);

void readStorageStatus() {
  if (!storageHealthQueue) return;
  if (xQueuePeek(storageHealthQueue, &localStorage, 0) != pdPASS) return;
  if (localStorage.ready && !storageInitialized) {
    storageInitialized = true;
    if (localStorage.pumpArmed) {
      pumpRebootHold = true;
      pumpFenceWanted = true;
      pumpSafetyLatchedOff = true;
      pumpLimitReason = "PUMP_REBOOT_HOLD";
      restoredIncidentEvent = true;
      // Recover the unresolved sequence while keeping GPIO off.
      setState(SystemState::FIRE);
    }
  }
}

void serviceStorage() {
  if (!durableStore.status().ready) return;
  FenceRequest target{};
  if (xQueuePeek(pumpFenceQueue, &target, 0) == pdPASS && target.revision != committedFenceRevision &&
      durableStore.armPump(target.armed)) committedFenceRevision = target.revision;
  EventReceipt ack{};
  if (xQueuePeek(committedAckQueue, &ack, 0) == pdPASS) {
    const auto* current = durableStore.head();
    const bool matchingHead = current && strcmp(current->id, ack.id) == 0;
    if (!matchingHead || durableStore.acknowledge(ack.id)) {
      xQueueReceive(committedAckQueue, &ack, 0);
      StoredEvent prior{};
      if (matchingHead) xQueueReceive(committedEventQueue, &prior, 0);
    }
  }
  AlarmEvent queued{};
  if (xQueuePeek(eventQueue, &queued, 0) == pdPASS) {
    size_t kind = 0;
    while (kind < eventKindCount && strcmp(eventKinds[kind].type, queued.type) != 0) ++kind;
    if (kind != eventKindCount) {
      DurableAlarm item{};
      snprintf(item.id, sizeof(item.id), "%s", queued.id);
      item.kind = kind;
      item.state = static_cast<uint8_t>(queued.state);
      item.uptime = queued.uptimeMs;
      item.occurred = queued.unixSeconds;
      item.disconnected = queued.disconnectGeneration;
      item.pumpOn = queued.pumpOn;
      item.pumpLimited = queued.pumpLimited;
      if (durableStore.enqueue(item)) xQueueReceive(eventQueue, &queued, 0);
    } else {
      // Producer types are fixed above. Keep invalid inputs observable and avoid head-of-line blocking.
      xQueueReceive(eventQueue, &queued, 0);
      storageBacklog = true;
    }
  }
  auto status = durableStore.status();
  status.pumpRevision = committedFenceRevision;
  if (storageBacklog) status.fault = true;
  xQueueOverwrite(storageHealthQueue, &status);
  if (const auto* head = durableStore.head()) {
    char prefix[120];
    snprintf(prefix, sizeof(prefix), "%s:%s:", DEVICE_ID, bootId);
    StoredEvent item{*head, strncmp(head->id, prefix, strlen(prefix)) != 0};
    xQueueOverwrite(committedEventQueue, &item);
  }
}

void storageTask(void*) {
  durableStore.open();
  auto status = durableStore.status();
  xQueueOverwrite(storageHealthQueue, &status);
  for (;;) {
    serviceStorage();
    vTaskDelay(pdMS_TO_TICKS(50));
  }
}

void serviceEventDelivery() {
  if (!storageTaskReady) return;
  StoredEvent item{};
  if (xQueuePeek(committedEventQueue, &item, 0) != pdPASS) return;
  const auto& event = item.record;
  if (event.kind >= eventKindCount || event.state > static_cast<uint8_t>(SystemState::POST_FIRE)) return;
  if (strcmp(acknowledgedEvent, event.id) == 0) {
    EventReceipt ack{};
    memcpy(ack.id, event.id, sizeof(ack.id));
    xQueueOverwrite(committedAckQueue, &ack);
    acknowledgedEvent[0] = '\0';
  }
  const unsigned long now = millis();
  const bool retry = strcmp(attemptedEvent, event.id) == 0;
  if (retry && now - lastEventAttemptAt < EVENT_RETRY_MS) return;
  snprintf(attemptedEvent, sizeof(attemptedEvent), "%s", event.id);
  lastEventAttemptAt = now;
  const auto& details = eventKinds[event.kind];
  StaticJsonDocument<780> doc;
  doc["deviceId"] = DEVICE_ID;
  doc["sourceEventId"] = event.id;
  doc["eventType"] = details.type;
  doc["severity"] = details.severity;
  doc["state"] = stateToString(static_cast<SystemState>(event.state));
  doc["message"] = details.message;
  doc["uptimeMs"] = event.uptime;
  if (event.occurred) doc["occurredAtUnix"] = event.occurred;
  const int64_t sentAt = time(nullptr);
  if (sentAt >= 1700000000) doc["sentAtUnix"] = sentAt;
  doc["historical"] = item.recovered || retry || event.disconnected != disconnectGeneration ||
                       now - event.uptime >= EVENT_RETRY_MS;
  doc["pumpOn"] = event.pumpOn != 0;
  doc["pumpLimited"] = event.pumpLimited != 0;
  WireFrame frame{};
  serializeJson(doc, frame.payload, sizeof(frame.payload));
  publishFrame(MQTT_EVENT_TOPIC, frame);
}

void publishStateTransitionEvent() {
  static SystemState lastPublished = SystemState::NORMAL;
  if (systemState == lastPublished) return;

  switch (systemState) {
    case SystemState::WARNING:
      publishEvent("SMOKE_WARNING", "WARNING", "Smoke/gas threshold exceeded");
      break;
    case SystemState::HIGH_RISK:
      publishEvent("HIGH_RISK", "HIGH", "Critical smoke + fast temperature rise");
      break;
    case SystemState::FIRE:
      publishEvent("FIRE_DETECTED", "CRITICAL", "Fire condition confirmed");
      break;
    case SystemState::SUPPRESSING:
      publishEvent("FIRE_SUPPRESSING", "CRITICAL", "Fire suppression state, fan forced OFF");
      break;
    case SystemState::POST_FIRE:
      publishEvent("FIRE_CLEARED", "INFO", "Flame cleared, waiting for reset");
      break;
    case SystemState::HOT:
      publishEvent("HIGH_TEMPERATURE", "WARNING", "Temperature above cooling threshold");
      break;
    default:
      break;
  }
  lastPublished = systemState;
}

void collectTelemetry() {
  if (!telemetryQueue) return;

  StaticJsonDocument<900> doc;
  doc["deviceId"] = DEVICE_ID;
  const bool freshDht = hasDhtSample && millis() - lastDhtSampleAt <= SENSOR_FRESHNESS_MS;
  if (freshDht && sensors.dhtOk) {
    doc["temperature"] = sensors.temperature;
    doc["humidity"] = sensors.humidity;
  } else {
    doc["temperature"] = nullptr;
    doc["humidity"] = nullptr;
  }
  if (freshDht && temperatureRateValid) doc["temperatureRate"] = sensors.temperatureRate;
  else doc["temperatureRate"] = nullptr;
  doc["dhtQuality"] = !hasDhtSample ? "MISSING" : !freshDht ? "STALE" : sensors.dhtOk ? "OK" : "INVALID";
  doc["smokeRaw"] = sensors.mq2Analog;
  doc["smokeLevel"] = sensors.smokeCritical ? "CRITICAL" : (sensors.gasDetected ? "WARNING" : "NORMAL");
  doc["flameDetected"] = sensors.flameDetected;
  doc["flameConfirmed"] = sensors.flameConfirmed;
  doc["state"] = stateToString(systemState);
  doc["mode"] = modeToString(systemMode);
  doc["fanOn"] = actuators.fanOn;
  doc["pumpOn"] = actuators.pumpOn;
  doc["buzzerOn"] = actuators.buzzerOn;
  doc["dhtOk"] = freshDht && sensors.dhtOk;
  doc["wifiRssi"] = transportStatus.rssi;
  const bool autoPump = systemState == SystemState::FIRE || systemState == SystemState::SUPPRESSING;
  const bool storageInterlock = !actuators.pumpOn && autoPump && (!storageInitialized || localStorage.fault);
  doc["pumpLimited"] = pumpSafetyLatchedOff || storageInterlock;
  if (pumpLimitReason) doc["pumpLimitReason"] = pumpLimitReason;
  else if (storageInterlock) doc["pumpLimitReason"] = "PUMP_STORAGE_UNAVAILABLE";
  doc["droppedEvents"] = droppedEvents;
  doc["outboxHealth"] = !storageTaskReady || localStorage.fault ? "FAULT"
    : !localStorage.ready ? "STARTING" : localStorage.corrupt ? "CORRUPT"
    : (localStorage.full || droppedEvents) ? "CAPACITY" : "OK";
  doc["outboxCorrupt"] = localStorage.corrupt;
  if (localStorage.epoch) doc["bootEpoch"] = localStorage.epoch;
  if (localStorage.epoch) doc["bootId"] = bootId;
  // Capture once after system clock synchronization, independent of transport retries.
  const int64_t epoch = time(nullptr);
  if (bootStartedAtUnix == 0 && epoch >= 1700000000) bootStartedAtUnix = epoch - millis() / 1000;
  if (localStorage.epoch && bootStartedAtUnix >= 1700000000) doc["bootStartedAtUnix"] = bootStartedAtUnix;
  if (epoch >= 1700000000) doc["sampledAtUnix"] = epoch;
  if (localStorage.epoch) doc["sequence"] = ++telemetrySequence;
  doc["uptimeMs"] = millis();

  WireFrame frame{};
  serializeJson(doc, frame.payload, sizeof(frame.payload));
  xQueueOverwrite(telemetryQueue, &frame);
}

// ============================================================
// OLED / SERIAL
// ============================================================
void showOLED() {
  if (!oledOk) return;

  display.clearDisplay();
  display.setTextColor(SH110X_WHITE);
  display.setTextSize(1);

  antam::WifiSetupDisplay setup{};
  if (wifiConnectivity.display(setup)) {
    display.setCursor(0, 0);
    display.println(setup.title);
    display.println("Ma xac thuc:");
    display.write(reinterpret_cast<const uint8_t*>(setup.proof), 12);
    display.println();
    display.println(setup.proof + 12);
    if (setup.accessKey[0]) {
      display.println("Mat khau SoftAP:");
      display.println(setup.accessKey);
    }
    display.display();
    return;
  }

  display.setCursor(0, 0);
  display.print("STATE:");
  display.println(stateToString(systemState));

  display.setCursor(0, 13);
  if (sensors.dhtOk) {
    display.print("T:"); display.print(sensors.temperature, 1); display.print("C ");
    display.print("H:"); display.print(sensors.humidity, 0); display.println("%");
  } else {
    display.println("DHT: ERROR");
  }

  display.setCursor(0, 26);
  display.print("MQ2:"); display.print(sensors.mq2Analog);
  display.print(" "); display.println(sensors.gasDetected ? "SMOKE" : "OK");

  display.setCursor(0, 39);
  display.print("FLAME:"); display.print(sensors.flameDetected ? "YES" : "NO");
  display.print(" F:"); display.println(actuators.fanOn ? "ON" : "OFF");

  display.setCursor(0, 52);
  display.print("P:"); display.print(actuators.pumpOn ? "ON" : "OFF");
  display.print(" M:"); display.println(modeToString(systemMode));

  display.display();
}

void showSerial() {
  Serial.println("================================================");
  Serial.printf("STATE=%s MODE=%s\n", stateToString(systemState), modeToString(systemMode));
  if (sensors.dhtOk) {
    Serial.printf("TEMP=%.1fC HUM=%.1f%% dT/dt=%.3f C/s\n",
                  sensors.temperature,
                  sensors.humidity,
                  sensors.temperatureRate);
  } else {
    Serial.println("DHT22=ERROR");
  }
  Serial.printf("MQ2_AO=%d MQ2_DO=%d GAS=%s CRITICAL=%s\n",
                sensors.mq2Analog,
                sensors.mq2Digital,
                sensors.gasDetected ? "YES" : "NO",
                sensors.smokeCritical ? "YES" : "NO");
  Serial.printf("FLAME_DO=%d DETECTED=%s CONFIRMED=%s\n",
                sensors.flameDigital,
                sensors.flameDetected ? "YES" : "NO",
                sensors.flameConfirmed ? "YES" : "NO");
  Serial.printf("FAN=%s PUMP=%s BUZZER=%s WIFI=%s MQTT=%s\n",
                actuators.fanOn ? "ON" : "OFF",
                actuators.pumpOn ? "ON" : "OFF",
                actuators.buzzerOn ? "ON" : "OFF",
                transportStatus.rssi != 0 ? "ONLINE" : "OFFLINE",
                transportStatus.ready ? "ONLINE" : "OFFLINE");
}

// ============================================================
// SETUP / LOOP
// ============================================================
void setup() {
  Serial.begin(115200);

  pinMode(MQ2_AO, INPUT);
  pinMode(MQ2_DO, INPUT);
  pinMode(FLAME_PIN, INPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  pinMode(BOM, OUTPUT);
  pinMode(QUAT, OUTPUT);
  pinMode(LED_RED, OUTPUT);
  pinMode(LED_GREEN, OUTPUT);

  analogReadResolution(12);
  analogSetPinAttenuation(MQ2_AO, ADC_11db);

  fanOff();
  pumpOff();
  buzzerOff();
  redLed(false);
  greenLed(false);

  dht.begin();
  Wire.begin(OLED_SDA, OLED_SCL);
  oledOk = display.begin(OLED_ADDRESS, true);

  if (oledOk) {
    display.clearDisplay();
    display.setTextColor(SH110X_WHITE);
    display.setTextSize(1);
    display.setCursor(14, 22);
    display.println("IOT FIRE SYSTEM");
    display.setCursor(28, 38);
    display.println("STARTING...");
    display.display();
  } else {
    Serial.println("[OLED] Not found");
  }

  snprintf(bootId, sizeof(bootId), "%08lx%08lx",
           static_cast<unsigned long>(esp_random()), static_cast<unsigned long>(esp_random()));
  commandQueue = xQueueCreate(8, sizeof(InboundCommand));
  responseQueue = xQueueCreate(8, sizeof(WireFrame));
  telemetryQueue = xQueueCreate(1, sizeof(WireFrame));
  eventQueue = xQueueCreate(EVENT_QUEUE_CAPACITY, sizeof(AlarmEvent));
  networkStatusQueue = xQueueCreate(1, sizeof(TransportStatus));
  committedEventQueue = xQueueCreate(1, sizeof(StoredEvent));
  committedAckQueue = xQueueCreate(1, sizeof(EventReceipt));
  storageHealthQueue = xQueueCreate(1, sizeof(StorageHealth));
  pumpFenceQueue = xQueueCreate(1, sizeof(FenceRequest));
  wifiConnectivity.prepare();
  if (eventQueue && committedEventQueue && committedAckQueue && storageHealthQueue && pumpFenceQueue)
    storageTaskReady = xTaskCreatePinnedToCore(storageTask, "durable-io", 6144, nullptr, 1, nullptr, 0) == pdPASS;
  transportReady = commandQueue && responseQueue && telemetryQueue && eventQueue && networkStatusQueue;
  if (transportReady) {
    transportReady = xTaskCreatePinnedToCore(networkTask, "mqtt-io", 12288, nullptr, tskIDLE_PRIORITY, nullptr, 0) == pdPASS;
  }
  if (!storageTaskReady) Serial.println("[STORAGE] Durable store unavailable");
  if (!transportReady) Serial.println("[MQTT] Transport unavailable; local rules remain active");
  stateEnteredAt = millis();
}

void serviceFlame(bool evaluate) {
  const unsigned long now = millis();
  if (localTickStarted && now - lastFlameReadAt < LOCAL_TICK_MS) return;
  if (!localTickStarted && lastFlameReadAt == now && now != 0) return;
  lastFlameReadAt = now;
  sensors.flameDigital = digitalRead(FLAME_PIN);
  sensors.flameDetected = sensors.flameDigital == LOW;
  updateFlameConfirmation(now);
  if (evaluate && sensors.flameConfirmed && systemState != SystemState::FIRE &&
      systemState != SystemState::SUPPRESSING) {
    evaluateStateMachine(false);
    applyActuators();
    publishStateTransitionEvent();
  }
}

void serviceNetwork() {
  static unsigned long lastReconnectAt = 0;
  static bool first = true;
  static bool previouslyConnected = false;
  const unsigned long now = millis();
  wifiConnectivity.tick(mqtt.connected());
  if (!wifiConnectivity.stationReady() && mqtt.connected()) mqttNetworkClient.stop();
  if (previouslyConnected && !mqtt.connected()) {
    ++disconnectGeneration;
    previouslyConnected = false;
    TransportStatus disconnected{false, 0, disconnectGeneration};
    xQueueOverwrite(networkStatusQueue, &disconnected);
  }
  if (first || now - lastReconnectAt >= 5000) {
    first = false;
    lastReconnectAt = now;
    if (wifiConnectivity.stationReady() && !mqtt.connected()) connectMqtt();
  }
  if (mqtt.connected()) mqtt.loop();
  const bool connected = mqtt.connected();
  if (previouslyConnected && !connected) ++disconnectGeneration;
  previouslyConnected = connected;
  TransportStatus status{connected, WiFi.status() == WL_CONNECTED ? WiFi.RSSI() : 0, disconnectGeneration};
  xQueueOverwrite(networkStatusQueue, &status);
  if (!connected) return;
  serviceEventDelivery();
  WireFrame frame{};
  if (xQueuePeek(responseQueue, &frame, 0) == pdPASS && publishFrame(MQTT_COMMAND_RESPONSE_TOPIC, frame)) {
    xQueueReceive(responseQueue, &frame, 0);
  }
  if (xQueueReceive(telemetryQueue, &frame, 0) == pdPASS) publishFrame(MQTT_TELEMETRY_TOPIC, frame);
}

void networkTask(void*) {
  wifiConnectivity.begin(DEVICE_ID, WIFI_SSID, WIFI_PASSWORD, oledOk);
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  if (MQTT_USE_TLS && strlen(MQTT_ROOT_CA) > 0) secureWifiClient.setCACert(MQTT_ROOT_CA);
  mqtt.setSocketTimeout(1);
  mqtt.setCallback(mqttCallback);
  mqtt.setBufferSize(1024);
  for (;;) {
    serviceNetwork();
    vTaskDelay(pdMS_TO_TICKS(10));
  }
}

void loop() {
  const unsigned long now = millis();
  if (localTickStarted && now - lastLocalTickAt < LOCAL_TICK_MS) {
    delay(1);
    return;
  }
  lastLocalTickAt = now;
  readStorageStatus();
  if (transportReady) {
    TransportStatus status{};
    if (xQueuePeek(networkStatusQueue, &status, 0) == pdPASS) {
      if ((transportStatus.ready && !status.ready) ||
          transportStatus.disconnectGeneration != status.disconnectGeneration) {
        manualFanRequest = manualPumpRequest = manualBuzzerRequest = manualBuzzerOverride = false;
      }
      transportStatus = status;
    }
  }

  if (resetRequested && time(nullptr) >= pendingResetExpiry) resetRequested = false;
  serviceFlame(false);
  const bool sensorDue = !localTickStarted || now - previousSensorAt >= SENSOR_INTERVAL_MS;
  localTickStarted = true;
  if (sensorDue) {
    previousSensorAt = now;
    readSensors();
  }
  // Heavy sensors control ordinary states and the risk timer at their original cadence.
  // Fast reads may confirm flame or move an existing incident through its own branch.
  if (sensorDue || sensors.flameConfirmed || systemState == SystemState::FIRE ||
      systemState == SystemState::SUPPRESSING || systemState == SystemState::POST_FIRE) {
    evaluateStateMachine(sensorDue);
  }
  applyActuators(sensorDue);
  const bool incident = systemState == SystemState::FIRE || systemState == SystemState::SUPPRESSING ||
                        systemState == SystemState::POST_FIRE;
  if (pumpFenceWanted && !actuators.pumpOn && !incident && !manualPumpRequest && !pumpRebootHold) {
    requestPumpFence(false);
  }
  if (pendingManualPump && (actuators.pumpOn || !manualPumpRequest || localStorage.fault ||
                            systemState != SystemState::NORMAL)) {
    const bool applied = actuators.pumpOn && manualPumpRequest && systemState == SystemState::NORMAL;
    finishCommand(pendingPumpId, "PUMP_ON", applied ? "APPLIED" : "REJECTED",
                  applied ? nullptr : "SAFETY_OUTPUT_LOCKED");
    pendingPumpId[0] = 0;
    pendingManualPump = false;
  }
  if (*pendingResetId && !resetRequested) {
    const bool applied = systemState == SystemState::NORMAL;
    finishCommand(pendingResetId, "RESET_ALARM", applied ? "APPLIED" : "REJECTED",
                  applied ? nullptr : time(nullptr) >= pendingResetExpiry ? "COMMAND_EXPIRED"
                  : resetBlockedReason());
    pendingResetId[0] = '\0';
  }
  publishStateTransitionEvent();

  if (transportReady) {
    InboundCommand incoming{};
    if (xQueueReceive(commandQueue, &incoming, 0) == pdPASS) {
      handleCommand(String(incoming.payload));
      publishStateTransitionEvent();
    }
  }
  wifiConnectivity.setPermitted(systemState == SystemState::NORMAL && !sensors.flameDetected &&
                                !sensors.gasDetected && !actuators.pumpOn && !pumpFenceWanted && !pumpRebootHold);

  static unsigned long lastTelemetryAt = 0;
  if (now - lastTelemetryAt >= TELEMETRY_INTERVAL_MS) {
    lastTelemetryAt = now;
    collectTelemetry();
  }
  if (now - previousOledAt >= OLED_INTERVAL_MS) {
    previousOledAt = now;
    showOLED();
  }
  if (now - previousSerialAt >= SERIAL_INTERVAL_MS) {
    previousSerialAt = now;
    showSerial();
  }
}
