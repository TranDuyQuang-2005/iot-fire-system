#pragma once

#include <ArduinoJson.h>
#include <DNSServer.h>
#include <Preferences.h>
#include <WebServer.h>
#include <WiFi.h>
#include <atomic>
#include <esp_idf_version.h>
#include <esp_wifi.h>
#include <freertos/semphr.h>
#include <time.h>
#include "provisioning_policy.h"
#include "wifi_profiles.h"
#include "wifi_scan_schedule.h"
#include "wifi_setup_page.h"

#ifndef ANTAM_BLE_PROVISIONING
#define ANTAM_BLE_PROVISIONING 1
#endif

#if ANTAM_BLE_PROVISIONING
#include <protocomm.h>
#include <protocomm_security1.h>
#include "provisioning_ble.h"
#endif

namespace antam {

struct WifiSetupDisplay {
  char title[23];
  char accessKey[17];
  char proof[25];
};

class WifiConnectivity {
 public:
  void prepare() {
    apiLock_ = xSemaphoreCreateMutex();
    displayQueue_ = xQueueCreate(1, sizeof(WifiSetupDisplay));
  }

  void setPermitted(bool permitted) { permitted_.store(permitted); }

  bool display(WifiSetupDisplay& frame) const {
    return permitted_.load() && displayQueue_ &&
           xQueuePeek(displayQueue_, &frame, 0) == pdPASS && frame.title[0];
  }

  void begin(const char* device, const char* legacySsid, const char* legacyPassword, bool hasDisplay) {
    snprintf(apName_, sizeof(apName_), "AnTam-%s-Setup", device);
    snprintf(bleName_, sizeof(bleName_), "AnTam-%s", device);
    hasDisplay_ = hasDisplay;
    WiFi.onEvent([this](arduino_event_id_t, arduino_event_info_t) { ++ipGeneration_; },
                 ARDUINO_EVENT_WIFI_STA_GOT_IP);
    WiFi.onEvent([this](arduino_event_id_t, arduino_event_info_t info) {
      scanStatus_.store(info.wifi_scan_done.status);
      ++scanEvents_;
    }, ARDUINO_EVENT_WIFI_SCAN_DONE);
#if defined(ANTAM_SCAN_DIAGNOSTICS)
    WiFi.onEvent([this](arduino_event_id_t, arduino_event_info_t) { ++associationGeneration_; },
                 ARDUINO_EVENT_WIFI_STA_CONNECTED);
    WiFi.onEvent([this](arduino_event_id_t, arduino_event_info_t info) { lastStaReason_.store(info.wifi_sta_disconnected.reason); },
                 ARDUINO_EVENT_WIFI_STA_DISCONNECTED);
#endif
    WiFi.mode(WIFI_STA);
    WiFi.setAutoReconnect(false);
    wifi_config_t old{};
    if (esp_wifi_get_config(WIFI_IF_STA, &old) == ESP_OK) {
      memcpy(seed_.ssid, old.sta.ssid, sizeof(old.sta.ssid));
      memcpy(seed_.password, old.sta.password, sizeof(old.sta.password));
    }
    if (!credentialsValid(seed_.ssid, seed_.password)) {
      seed_ = {};
      if (credentialsValid(legacySsid, legacyPassword)) {
        strlcpy(seed_.ssid, legacySsid, sizeof(seed_.ssid));
        strlcpy(seed_.password, legacyPassword, sizeof(seed_.password));
      }
    }
    WiFi.persistent(false);
    volatileWifi_ = esp_wifi_set_storage(WIFI_STORAGE_RAM) == ESP_OK;
    if (volatileWifi_) WiFi.disconnect(false, false);
    storageReady_ = store_.begin("antam-net", false);
    if (storageReady_ && store_.isKey("profiles")) {
      WifiProfiles saved{};
      if (store_.getBytesLength("profiles") == sizeof(saved) &&
          store_.getBytes("profiles", &saved, sizeof(saved)) == sizeof(saved) && saved.valid()) {
        profiles_ = saved;
        seed_ = {};
      } else {
        storageReady_ = false;
      }
    }
    http_.collectHeaders(headers_, 1);
    http_.on("/", HTTP_GET, [this] {
      if (!apPeer()) { http_.send(404); return; }
      http_.sendHeader("Cache-Control", "no-store");
      http_.send_P(200, "text/html; charset=utf-8", WifiSetupPage);
    });
    http_.on("/api", HTTP_POST, [this] { serveApi(); });
    http_.onNotFound([this] {
      if (apPeer() && http_.method() == HTTP_GET) {
        http_.sendHeader("Location", "http://192.168.4.1/", true);
        http_.send(302, "text/plain", "");
      } else http_.send(404);
    });
  }

  void tick(bool mqttConnected) {
    const auto now = millis();
    readSerial();
    if (apOpen_ && permitted_.load()) {
      dns_.processNextRequest();
      http_.handleClient();
    }
    if (!apiLock_) {
      wifiOnline_ = WiFi.status() == WL_CONNECTED && WiFi.localIP() != IPAddress();
      serviceStation(now);
      return;
    }
    Guard guard(apiLock_);
    if (!guard) return;
    policy_.tick(now);
    mqttOnline_ = mqttConnected;
    wifiOnline_ = WiFi.status() == WL_CONNECTED && WiFi.localIP() != IPAddress();
    if (mode_ != Mode::None &&
        (!policy_.available(now, permitted_.load()) ||
         (closing_ && deadlineReached(now, finishAt_)))) stopSetup();
#if ANTAM_BLE_PROVISIONING
    serviceBleDiscovery(now);
#endif
    if (pending_.op != Op::None) applyPending(now);
    if (scanActive_) finishScan(now);
    serviceStation(now);
    if (mode_ == Mode::None && policy_.mayOpenAutomatically(
          now, permitted_.load(), wifiOnline_, cycleExhausted_)) open(Mode::Automatic, now);
  }

  bool stationReady() const { return wifiOnline_ && !testing_; }

 private:
  enum class Mode { None, AP, BLE, Serial, Automatic };
  enum class Op { None, Scan, Connect, Priority, Forget, Close };
  struct Request {
    Op op = Op::None;
    WifiProfile profile{};
    int index = -1;
    bool remember = false;
  };
  struct ScanResult { char ssid[33]; int32_t rssi; bool secured; };
  class Guard {
   public:
    explicit Guard(SemaphoreHandle_t lock, TickType_t wait = 0)
        : lock_(lock && xSemaphoreTake(lock, wait) == pdTRUE ? lock : nullptr) {}
    ~Guard() { if (lock_) xSemaphoreGive(lock_); }
    explicit operator bool() const { return lock_ != nullptr; }
   private:
    SemaphoreHandle_t lock_;
  };

  static constexpr uint32_t SavedConnectMs = 11000;
  static constexpr uint32_t TrialConnectMs = 15000;
  static constexpr uint8_t MaxResults = 12;
  Preferences store_;
  WifiProfiles profiles_{};
  WifiProfile seed_{};
  WifiProfile attempt_{};
  Request pending_{};
  ScanResult scan_[MaxResults]{};
  SemaphoreHandle_t apiLock_ = nullptr;
  QueueHandle_t displayQueue_ = nullptr;
  std::atomic<bool> permitted_{false};
  std::atomic<uint32_t> ipGeneration_{0};
  const char* headers_[1] = {"Authorization"};
  WebServer http_{80};
  DNSServer dns_;
  ProvisioningPolicy policy_;
  Mode mode_ = Mode::None;
  char apName_[33]{};
  char bleName_[30]{};
  char proof_[25]{};
  char apKey_[17]{};
  char serialLine_[384]{};
  size_t serialSize_ = 0;
  bool serialDiscard_ = false;
  bool hasDisplay_ = false;
  bool storageReady_ = false;
  bool volatileWifi_ = false;
  bool wifiOnline_ = false;
  bool mqttOnline_ = false;
  bool scanActive_ = false;
  std::atomic<uint32_t> scanEvents_{0};
  std::atomic<uint32_t> scanStatus_{0};
  uint32_t scanEventsAtStart_ = 0;
  uint32_t scanStarted_ = 0;
  uint32_t scanRetryAfter_ = 0;
  bool connecting_ = false;
  bool testing_ = false;
  bool remember_ = false;
  bool seedTried_ = false;
  bool closing_ = false;
  bool apOpen_ = false;
  bool cycleExhausted_ = false;
  uint8_t tried_ = 0;
  uint8_t scanCount_ = 0;
  uint8_t attemptIndex_ = NoProfile;
  uint8_t activeIndex_ = NoProfile;
  uint32_t finishAt_ = 0;
  uint32_t setupRetryAt_ = 0;
#if defined(ANTAM_SCAN_DIAGNOSTICS)
  uint32_t scanDiagnosticId_ = 0;
  std::atomic<uint32_t> associationGeneration_{0};
  std::atomic<unsigned> lastStaReason_{0};
  uint32_t startingAssociationGeneration_ = 0;
#endif
  uint32_t connectDeadline_ = 0;
  uint32_t startingIpGeneration_ = 0;
  uint32_t nextAttemptAt_ = 0;
  uint32_t waitMs_ = 5000;
  uint32_t clockStampAt_ = 0;
  const char* phase_ = "ready";
#if ANTAM_BLE_PROVISIONING
  ProvisioningBle ble_;
  bool discoveryAttempted_ = false;
  bool discoveryReady_ = false;
  uint32_t requestedLink_ = 0;
  protocomm_t* protocol_ = nullptr;
#if ESP_IDF_VERSION_MAJOR >= 5
  protocomm_security1_params_t security_{};
#else
  protocomm_security_pop_t security_{};
#endif
  uint32_t bleSession_ = 0;
#endif

  static void randomHex(char* output, size_t digits) {
    constexpr char hex[] = "0123456789abcdef";
    for (size_t offset = 0; offset < digits; offset += 8) {
      auto entropy = esp_random();
      for (size_t i = offset; i < digits && i < offset + 8; ++i, entropy >>= 4) output[i] = hex[entropy & 15];
    }
    output[digits] = 0;
  }

  bool open(Mode mode, uint32_t now) {
    if (!volatileWifi_ || mode_ != Mode::None || !policy_.mayOpen(now, permitted_.load()) ||
        (setupRetryAt_ && !deadlineReached(now, setupRetryAt_)) ||
        (mode != Mode::Serial && (!hasDisplay_ || !displayQueue_))) return false;
    randomHex(proof_, 24);
    if (mode == Mode::AP || mode == Mode::Automatic) {
      randomHex(apKey_, 16);
      apOpen_ = WiFi.softAP(apName_, apKey_, 1, 0, 1);
      if (apOpen_) {
        dns_.start(53, "*", WiFi.softAPIP());
        http_.begin();
      } else {
        WiFi.softAPdisconnect(true);
      }
    }
    const bool bleOpen = (mode == Mode::BLE || mode == Mode::Automatic) && startBle();
    if (!apOpen_ && !bleOpen && mode != Mode::Serial) {
      setupRetryAt_ = now + 10000;
      memset(proof_, 0, sizeof(proof_));
      memset(apKey_, 0, sizeof(apKey_));
      return false;
    }
    mode_ = mode;
    setupRetryAt_ = 0;
    policy_.opened(now);
    phase_ = "ready";
    WifiSetupDisplay frame{};
    if (mode != Mode::Serial && displayQueue_) {
      strlcpy(frame.title, apOpen_ ? "An Tam WiFi Setup" : bleName_, sizeof(frame.title));
      strlcpy(frame.proof, proof_, sizeof(frame.proof));
      if (apOpen_) strlcpy(frame.accessKey, apKey_, sizeof(frame.accessKey));
      xQueueOverwrite(displayQueue_, &frame);
    }
    return true;
  }

  void stopSetup() {
    if (apOpen_) {
      http_.stop();
      dns_.stop();
      WiFi.softAPdisconnect(true);
      apOpen_ = false;
    }
    stopBle();
    if (scanActive_) {
      esp_wifi_scan_stop();
      WiFi.scanDelete();
      scanActive_ = false;
    }
    if (testing_) abortTest(millis(), "failed");
    pending_ = {};
    mode_ = Mode::None;
    policy_.closed(millis());
    closing_ = false;
    memset(proof_, 0, sizeof(proof_));
    memset(apKey_, 0, sizeof(apKey_));
    if (displayQueue_) {
      WifiSetupDisplay frame{};
      xQueueOverwrite(displayQueue_, &frame);
    }
  }

  bool apPeer() {
    return apOpen_ && WiFi.softAPIP() != IPAddress() &&
           http_.client().localIP() == WiFi.softAPIP();
  }

  bool authorizedAP() {
    if (!apPeer()) return false;
    const String authorization = http_.header("Authorization");
    if (authorization.length() != 31 || !authorization.startsWith("Bearer ")) return false;
    uint8_t difference = 0;
    for (size_t index = 0; index < 24; ++index) difference |= authorization[index + 7] ^ proof_[index];
    return difference == 0;
  }

  void serveApi() {
    http_.sendHeader("Cache-Control", "no-store");
    http_.sendHeader("X-Content-Type-Options", "nosniff");
    const String body = http_.arg("plain");
    String response;
    unsigned status = 200;
    {
      Guard guard(apiLock_);
      if (!guard) {
        response = "{\"error\":\"busy\"}";
      } else if (!policy_.mayUse(millis(), permitted_.load(), ProvisioningPolicy::Owner::Portal) ||
                 !authorizedAP()) {
        if (apPeer() && policy_.mayUse(millis(), permitted_.load(), ProvisioningPolicy::Owner::Portal))
          policy_.rejectedProof();
        response = "{\"error\":\"denied\"}";
        status = 403;
      } else {
        response = accept(ProvisioningPolicy::Owner::Portal, body.c_str(), body.length());
      }
    }
    http_.send(status, "application/json", response);
  }

  String accept(ProvisioningPolicy::Owner expected, const char* input, size_t size) {
    if (!policy_.authorize(millis(), permitted_.load(), expected)) return "{\"error\":\"denied\"}";
    JsonDocument message;
    if (!size || size > 320 || deserializeJson(message, input, size, DeserializationOption::NestingLimit(2)) ||
        !message.is<JsonObject>() || !message["op"].is<const char*>()) return "{\"error\":\"invalid\"}";
    const char* op = message["op"];
    if (strcmp(op, "state") == 0) {
      JsonDocument result;
      result["wifi"] = wifiOnline_;
      result["mqtt"] = mqttOnline_ && wifiOnline_ && !testing_;
      result["phase"] = phase_;
      result["profiles"] = profiles_.count;
      result["networks"] = scanCount_;
      if (stationReady()) result["activeSsid"] = WiFi.SSID();
#if defined(ANTAM_SCAN_DIAGNOSTICS)
      if (scanDiagnosticId_) result["scanId"] = scanDiagnosticId_;
#endif
#if defined(ANTAM_BUILD_ID)
      result["build"] = ANTAM_BUILD_ID;
#endif
      String response;
      serializeJson(result, response);
      return response;
    }
    const int index = message["index"] | -1;
    if (strcmp(op, "profile") == 0 || strcmp(op, "result") == 0) {
      if (index < 0) return "{\"error\":\"invalid\"}";
      JsonDocument result;
      if (strcmp(op, "profile") == 0 && index < profiles_.count) {
        const auto& profile = profiles_.entries[index];
        result["ssid"] = profile.ssid;
        result["priority"] = profile.priority;
        result["lastSuccessUtc"] = profile.lastSuccessUtc;
        result["recent"] = profiles_.recent == index;
      } else if (strcmp(op, "result") == 0 && index < scanCount_) {
        result["ssid"] = scan_[index].ssid;
        result["rssi"] = scan_[index].rssi;
        result["secured"] = scan_[index].secured;
      } else return "{\"error\":\"invalid\"}";
      String response;
      serializeJson(result, response);
      return response;
    }
    if (strcmp(op, "close") == 0 && pending_.op == Op::None) {
      pending_.op = Op::Close;
      return "{\"phase\":\"accepted\"}";
    }
    if (closing_ || pending_.op != Op::None || testing_ || scanActive_) return "{\"error\":\"busy\"}";
    Request request{};
    if (strcmp(op, "scan") == 0) {
      request.op = Op::Scan;
    } else if (strcmp(op, "connect") == 0) {
      const JsonString ssid = message["ssid"].as<JsonString>();
      const JsonString password = message["password"].as<JsonString>();
      const int priority = message["priority"] | 0;
      if (ssid.isNull() || password.isNull() || ssid.size() != strlen(ssid.c_str()) ||
          password.size() != strlen(password.c_str()) || !credentialsValid(ssid.c_str(), password.c_str()) ||
          priority < 0 || priority > 9 || !message["remember"].is<bool>()) return "{\"error\":\"invalid\"}";
      request.op = Op::Connect;
      strlcpy(request.profile.ssid, ssid.c_str(), sizeof(request.profile.ssid));
      strlcpy(request.profile.password, password.c_str(), sizeof(request.profile.password));
      request.profile.priority = priority;
      request.remember = message["remember"];
      const auto found = profiles_.find(request.profile.ssid);
      if (found < profiles_.count && message["priority"].isNull()) request.profile.priority = profiles_.entries[found].priority;
      if (request.remember && found == NoProfile && profiles_.count == WifiCapacity) return "{\"error\":\"full\"}";
      if (request.remember && !storageReady_) return "{\"error\":\"storage\"}";
    } else if (strcmp(op, "priority") == 0 || strcmp(op, "forget") == 0) {
      const int priority = message["priority"] | -1;
      if (index < 0 || index >= profiles_.count) return "{\"error\":\"invalid\"}";
      if (!storageReady_) return "{\"error\":\"storage\"}";
      if (strcmp(op, "priority") == 0) {
        if (priority < 0 || priority > 9) return "{\"error\":\"invalid\"}";
        request.op = Op::Priority;
        request.profile.priority = priority;
      } else request.op = Op::Forget;
      request.index = index;
    } else return "{\"error\":\"invalid\"}";
    pending_ = request;
    phase_ = "busy";
    return "{\"phase\":\"accepted\"}";
  }

  bool commit(const WifiProfiles& next) {
    if (!storageReady_ || !next.valid() || !permitted_.load()) return false;
    if (memcmp(&profiles_, &next, sizeof(next)) != 0 && store_.putBytes("profiles", &next, sizeof(next)) != sizeof(next))
      return false;
    profiles_ = next;
    return true;
  }

  void applyPending(uint32_t now) {
    // An association already in flight owns the station radio until it settles.
    if (pending_.op == Op::Scan && (!wifiScanCanStart(connecting_) ||
        (scanRetryAfter_ && !deadlineReached(now, scanRetryAfter_)))) return;
    const auto request = pending_;
    pending_ = {};
    if (mode_ == Mode::None || !permitted_.load()) return;
    switch (request.op) {
      case Op::None: break;
      case Op::Close:
        stopSetup();
        break;
      case Op::Scan: {
        scanCount_ = 0;
#if defined(ANTAM_SCAN_DIAGNOSTICS)
        ++scanDiagnosticId_;
        const auto heapBefore = ESP.getFreeHeap();
#endif
        WiFi.scanDelete();
        scanRetryAfter_ = 0;
        scanEventsAtStart_ = scanEvents_.load();
        scanStarted_ = now;
        // Arduino ESP32 2.0.17 sets the active minimum to 100 ms.
        const int started = WiFi.scanNetworks(true, false, false, 120);
        scanActive_ = started == WIFI_SCAN_RUNNING;
        phase_ = scanActive_ ? "busy" : "failed";
#if defined(ANTAM_SCAN_DIAGNOSTICS)
        Serial.printf("[WIFI_SCAN] id=%lu stage=start rc=%d mode=%d sta=%d reconnect=%u heap_before=%lu heap_after=%lu\n",
                      (unsigned long)scanDiagnosticId_, started, int(WiFi.getMode()), int(WiFi.status()),
                      unsigned(connecting_), (unsigned long)heapBefore, (unsigned long)ESP.getFreeHeap());
#endif
        break;
      }
      case Op::Connect:
        testing_ = true;
        remember_ = request.remember;
        startStation(request.profile, NoProfile, now);
        break;
      case Op::Priority:
      case Op::Forget: {
        auto next = profiles_;
        if (request.index >= next.count) { phase_ = "invalid"; break; }
        if (request.op == Op::Forget) next.remove(request.index);
        else next.entries[request.index].priority = request.profile.priority;
        if (!commit(next)) { phase_ = "storage"; break; }
        if (request.op == Op::Forget && connecting_ && attemptIndex_ < WifiCapacity) {
          WiFi.disconnect(false, false);
          wifiOnline_ = false;
          connecting_ = false;
          attempt_ = {};
          nextAttemptAt_ = now;
        } else if (request.op == Op::Forget && activeIndex_ == request.index) {
          WiFi.disconnect(false, false);
          wifiOnline_ = false;
          activeIndex_ = NoProfile;
          nextAttemptAt_ = now;
        } else if (request.op == Op::Forget && activeIndex_ < WifiCapacity && activeIndex_ > request.index) --activeIndex_;
        tried_ = 0;
        phase_ = "updated";
        break;
      }
    }
  }

  void finishScan(uint32_t now) {
    const bool eventReceived = scanEvents_.load() != scanEventsAtStart_;
    if (wifiScanWaiting(now, scanStarted_, eventReceived)) return;
    int result = WIFI_SCAN_FAILED;
    if (eventReceived) {
      // The Arduino event dispatcher has already cached the completed scan records.
      if (scanStatus_.load() == 0) result = WiFi.scanComplete();
    } else {
      esp_wifi_scan_stop();
      // Release the Arduino scanning flag after an aborted scan whose callback is missing.
      WiFi.scanComplete();
      scanRetryAfter_ = now + 500;
    }
    scanActive_ = false;
    for (int i = 0; i < result; ++i) {
      const auto ssid = WiFi.SSID(i);
      if (!ssid.length() || !credentialsValid(ssid.c_str(), "")) continue;
      int index = 0;
      while (index < scanCount_ && strcmp(scan_[index].ssid, ssid.c_str()) != 0) ++index;
      const int32_t signal = WiFi.RSSI(i);
      if (index < scanCount_ && scan_[index].rssi >= signal) continue;
      if (index == MaxResults) continue;
      if (index == scanCount_) ++scanCount_;
      strlcpy(scan_[index].ssid, ssid.c_str(), sizeof(scan_[index].ssid));
      scan_[index].rssi = signal;
      scan_[index].secured = WiFi.encryptionType(i) != WIFI_AUTH_OPEN;
    }
    if (eventReceived) WiFi.scanDelete();
    phase_ = result >= 0 ? "scan_ready" : "failed";
#if defined(ANTAM_SCAN_DIAGNOSTICS)
    Serial.printf("[WIFI_SCAN] id=%lu stage=complete rc=%d elapsed_ms=%lu networks=%u mode=%d sta=%d reconnect=%u heap_after=%lu sdk_event=%u sdk_status=%lu\n",
                  (unsigned long)scanDiagnosticId_, result, (unsigned long)(now - scanStarted_),
                  unsigned(scanCount_), int(WiFi.getMode()), int(WiFi.status()), unsigned(connecting_),
                  (unsigned long)ESP.getFreeHeap(), unsigned(eventReceived),
                  (unsigned long)(eventReceived ? scanStatus_.load() : UINT32_MAX));
#endif
  }

  void startStation(const WifiProfile& profile, uint8_t index, uint32_t now) {
    attempt_ = profile;
    attemptIndex_ = index;
    activeIndex_ = NoProfile;
    WiFi.disconnect(false, false);
    wifiOnline_ = false;
    startingIpGeneration_ = ipGeneration_.load();
#if defined(ANTAM_SCAN_DIAGNOSTICS)
    startingAssociationGeneration_ = associationGeneration_.load();
    lastStaReason_.store(0);
#endif
    WiFi.begin(profile.ssid, profile.password[0] ? profile.password : nullptr);
    connecting_ = true;
    connectDeadline_ = now + (testing_ ? TrialConnectMs : SavedConnectMs);
  }

  void abortTest(uint32_t now, const char* outcome) {
    WiFi.disconnect(false, false);
    wifiOnline_ = false;
    testing_ = connecting_ = false;
    attempt_ = {};
    phase_ = outcome;
    tried_ = 0;
    seedTried_ = false;
    nextAttemptAt_ = now;
  }

  static uint32_t utc() {
    const auto value = time(nullptr);
    return value >= 1700000000 && value <= UINT32_MAX ? static_cast<uint32_t>(value) : 0;
  }

  void associated(uint32_t now) {
    cycleExhausted_ = false;
    connecting_ = false;
    activeIndex_ = attemptIndex_;
    if (testing_) {
      if (remember_) {
        auto next = profiles_;
        attempt_.lastSuccessUtc = utc();
        if (!next.put(attempt_, activeIndex_)) { abortTest(now, "full"); return; }
        next.recent = activeIndex_;
        if (!commit(next)) { abortTest(now, "storage"); return; }
        seed_ = {};
      }
      testing_ = false;
      phase_ = remember_ ? "connected" : "temporary";
      closing_ = true;
      finishAt_ = now + 6500;
    } else if (attemptIndex_ == NoProfile && !profiles_.count && seed_.ssid[0]) {
      auto next = profiles_;
      attempt_.lastSuccessUtc = utc();
      if (next.put(attempt_, activeIndex_)) {
        next.recent = activeIndex_;
        if (commit(next)) seed_ = {};
        else activeIndex_ = NoProfile;
      }
    }
    attempt_ = {};
    tried_ = 0;
    seedTried_ = false;
    waitMs_ = 5000;
    clockStampAt_ = now + 60000;
    nextAttemptAt_ = now + 2000;
    if (mode_ == Mode::Automatic && policy_.owner() == ProvisioningPolicy::Owner::None) stopSetup();
  }

  void serviceStation(uint32_t now) {
    if (connecting_) {
      if (wifiOnline_ && ipGeneration_.load() != startingIpGeneration_ && WiFi.SSID() == attempt_.ssid) {
        associated(now);
        return;
      }
      if (!deadlineReached(now, connectDeadline_)) return;
      if (testing_) {
#if defined(ANTAM_SCAN_DIAGNOSTICS)
        Serial.printf("[WIFI_TRIAL] association_event=%u ip_event=%u last_disconnect_reason=%u\n",
                      unsigned(associationGeneration_.load() != startingAssociationGeneration_),
                      unsigned(ipGeneration_.load() != startingIpGeneration_), lastStaReason_.load());
#endif
        abortTest(now, "failed");
        return;
      }
      connecting_ = false;
      attempt_ = {};
      if (wifiOnline_) {
        WiFi.disconnect(false, false);
        wifiOnline_ = false;
      }
    }
    if (wifiOnline_) {
      if (permitted_.load() && deadlineReached(now, clockStampAt_)) {
        const auto stamp = utc();
        if (activeIndex_ < profiles_.count &&
            (profiles_.recent != activeIndex_ || (stamp && profiles_.entries[activeIndex_].lastSuccessUtc == 0))) {
          auto next = profiles_;
          next.recent = activeIndex_;
          if (stamp) next.entries[activeIndex_].lastSuccessUtc = stamp;
          commit(next);
        } else if (storageReady_ && !profiles_.count && seed_.ssid[0] && WiFi.SSID() == seed_.ssid) {
          auto next = profiles_;
          auto initial = seed_;
          initial.lastSuccessUtc = stamp;
          uint8_t index;
          if (next.put(initial, index)) {
            next.recent = index;
            if (commit(next)) { activeIndex_ = index; seed_ = {}; }
          }
        }
        clockStampAt_ = now + 60000;
      }
      return;
    }
    if (!volatileWifi_ || wifiScanOwnsRadio(pending_.op == Op::Scan, scanActive_) ||
        !deadlineReached(now, nextAttemptAt_)) return;
    const auto index = profiles_.next(tried_);
    if (index < profiles_.count) {
      tried_ |= 1U << index;
      startStation(profiles_.entries[index], index, now);
    } else if (!profiles_.count && seed_.ssid[0] && !seedTried_) {
      seedTried_ = true;
      startStation(seed_, NoProfile, now);
    } else {
      tried_ = 0;
      seedTried_ = false;
      cycleExhausted_ = true;
      nextAttemptAt_ = now + waitMs_;
      waitMs_ = min(60000UL, 2UL * waitMs_);
    }
  }

  void readSerial() {
    for (uint8_t read = 0; read < 48 && Serial.available(); ++read) {
      const int byte = Serial.read();
      if (byte == '\r') continue;
      if (byte == '\n') {
        if (!serialDiscard_ && serialSize_) {
          serialLine_[serialSize_] = 0;
          onSerial();
        }
        memset(serialLine_, 0, sizeof(serialLine_));
        serialSize_ = 0;
        serialDiscard_ = false;
      } else if (serialSize_ < sizeof(serialLine_) - 1 && !serialDiscard_) {
        serialLine_[serialSize_++] = char(byte);
      } else serialDiscard_ = true;
    }
  }

  void onSerial() {
    if (strncmp(serialLine_, "WIFI ", 5) != 0) return;
    Guard guard(apiLock_);
    if (!guard) { Serial.println("[WIFI_SETUP] busy"); return; }
    const char* command = serialLine_ + 5;
    const auto now = millis();
    if (strcmp(command, "STOP") == 0) {
      if (mode_ != Mode::None) stopSetup();
      Serial.println("[WIFI_SETUP] closed");
    } else if (strcmp(command, "AP") == 0 || strcmp(command, "BLE") == 0 || strcmp(command, "USB") == 0) {
      const Mode mode = strcmp(command, "AP") == 0 ? Mode::AP : strcmp(command, "BLE") == 0 ? Mode::BLE : Mode::Serial;
      Serial.println(open(mode, now) ? "[WIFI_SETUP] opened" : "[WIFI_SETUP] unavailable");
    } else if (strcmp(command, "STATS") == 0) {
      Serial.printf("[WIFI_SETUP] heap_free=%lu heap_min=%lu network_stack_min=%lu wifi=%u mqtt=%u\n",
                    static_cast<unsigned long>(ESP.getFreeHeap()),
                    static_cast<unsigned long>(ESP.getMinFreeHeap()),
                    static_cast<unsigned long>(uxTaskGetStackHighWaterMark(nullptr)),
                    unsigned(stationReady()), unsigned(mqttOnline_ && stationReady()));
    } else if (strncmp(command, "JSON ", 5) == 0 && mode_ == Mode::Serial) {
      const auto response = accept(ProvisioningPolicy::Owner::Serial, command + 5, strlen(command + 5));
      Serial.print("[WIFI_SETUP] ");
      Serial.println(response);
    }
  }

  bool startBle() {
#if ANTAM_BLE_PROVISIONING
    if (!discoveryReady_) return false;
    protocol_ = protocomm_new();
    if (!protocol_) return false;
    security_.data = reinterpret_cast<const uint8_t*>(proof_);
    security_.len = 24;
    if (protocomm_set_security(protocol_, "prov-session", &protocomm_security1, &security_) == ESP_OK &&
        protocomm_add_endpoint(protocol_, "antam", receiveBle, this) == ESP_OK) return true;
    stopBle();
#endif
    return false;
  }

  void stopBle() {
#if ANTAM_BLE_PROVISIONING
    if (!protocol_) return;
    if (bleSession_) protocomm_close_session(protocol_, bleSession_);
    protocomm_delete(protocol_);
    protocol_ = nullptr;
    bleSession_ = 0;
    ble_.disconnect();
#endif
  }

#if ANTAM_BLE_PROVISIONING
  void serviceBleDiscovery(uint32_t now) {
    if (!discoveryAttempted_ && hasDisplay_ && displayQueue_ && permitted_.load()) {
      discoveryAttempted_ = true;
      discoveryReady_ = ble_.begin(bleName_, dispatchBle, this);
    }
    const auto link = ble_.sessionId();
    if (bleSession_ && bleSession_ != link && protocol_) {
      if (policy_.owner() == ProvisioningPolicy::Owner::Bluetooth) {
        stopSetup();
      } else {
        protocomm_close_session(protocol_, bleSession_);
        bleSession_ = 0;
      }
    }
    if (requestedLink_) {
      const auto request = requestedLink_;
      requestedLink_ = 0;
      if (link == request && mode_ == Mode::None) open(Mode::BLE, now);
    }
    if (discoveryReady_ && (!protocol_ || policy_.owner() != ProvisioningPolicy::Owner::Bluetooth))
      ble_.expireIdleConnection(now, protocol_ ? 90000 : 15000);
  }

  static void dispatchBle(void* context, ProvisioningBle::Endpoint target, uint32_t session,
                          const uint8_t* input, size_t size, NimBLECharacteristic& item) {
    auto& self = *static_cast<WifiConnectivity*>(context);
    Guard guard(self.apiLock_, pdMS_TO_TICKS(25));
    const auto now = millis();
    const auto owner = ProvisioningPolicy::Owner::Bluetooth;
    const bool safe = self.permitted_.load();
    if (target == ProvisioningBle::Endpoint::Open) {
      uint8_t result = guard ? 2 : 0;
      if (guard && session && input && size == 1 && input[0] == 1) {
        if (self.protocol_ && self.policy_.mayUse(now, safe, owner)) result = 1;
        else if (self.mode_ == Mode::None && self.policy_.mayOpen(now, safe)) {
          self.requestedLink_ = session;
          result = 0;
        }
      }
      item.setValue(&result, 1);
      return;
    }
    const uint8_t empty = 0;
    // An error cannot leave a previous response readable from this characteristic.
    item.setValue(&empty, 0);
    if (!guard || !session || !size || size > 320 || !self.protocol_ ||
        !self.policy_.mayUse(now, safe, owner)) return;
    const bool handshake = target == ProvisioningBle::Endpoint::Session;
    if (handshake) {
      if (!self.policy_.beginHandshake(now, safe) || (self.bleSession_ && self.bleSession_ != session)) return;
      if (!self.bleSession_) {
        if (protocomm_open_session(self.protocol_, session) != ESP_OK) return;
        self.bleSession_ = session;
      }
    } else if (self.bleSession_ != session) return;
    uint8_t* output = nullptr;
    ssize_t length = 0;
    const auto result = protocomm_req_handle(self.protocol_, handshake ? "prov-session" : "antam",
                                              session, input, size, &output, &length);
    if (result == ESP_OK && output && length > 0) item.setValue(output, length);
    else if (handshake) self.policy_.rejectedProof();
#if defined(ANTAM_SCAN_DIAGNOSTICS)
    if (!handshake && self.scanDiagnosticId_) {
      Serial.printf("[WIFI_SCAN] id=%lu stage=gatt request_bytes=%u response_bytes=%u result=%d att=write_read\n",
                    (unsigned long)self.scanDiagnosticId_, unsigned(size), length > 0 ? unsigned(length) : 0,
                    int(result));
    }
#endif
    free(output);
  }

  static esp_err_t receiveBle(uint32_t session, const uint8_t* input, ssize_t size,
                              uint8_t** output, ssize_t* length, void* context) {
    auto& self = *static_cast<WifiConnectivity*>(context);
    // protocomm calls this only on its protected endpoint. The radio dispatcher holds apiLock_.
    if (size <= 0 || size > 320 || self.bleSession_ != session) return ESP_FAIL;
    const auto response = self.accept(ProvisioningPolicy::Owner::Bluetooth,
                                      reinterpret_cast<const char*>(input), size);
    *length = response.length();
    *output = static_cast<uint8_t*>(malloc(*length));
    if (!*output) return ESP_ERR_NO_MEM;
    memcpy(*output, response.c_str(), *length);
    return ESP_OK;
  }
#endif
};

}  // namespace antam
