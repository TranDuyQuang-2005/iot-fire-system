#pragma once

#include <Arduino.h>
#include <NimBLEDevice.h>
#include <atomic>

namespace antam {

// The radio supplies opaque packets to ESP-IDF protocomm. No security
// operations are implemented by this transport.
class ProvisioningBle : private NimBLEServerCallbacks, private NimBLECharacteristicCallbacks {
 public:
  enum class Endpoint { Open, Session, Settings };
  using Receiver = void (*)(void*, Endpoint, uint32_t, const uint8_t*, size_t, NimBLECharacteristic&);

  bool begin(const char* name, Receiver receiver, void* user) {
    if (!NimBLEDevice::init(name)) return false;
    receiver_ = receiver;
    user_ = user;
    NimBLEDevice::setMTU(247);
    server_ = NimBLEDevice::createServer();
    if (!server_) return false;
    server_->setCallbacks(this, false);
    server_->advertiseOnDisconnect(true);
    auto* service = server_->createService("7811ee00-b439-4c95-901b-d03960998206");
    if (!service) return false;
    open_ = endpoint(service, "7811ff50-b439-4c95-901b-d03960998206", 1);
    session_ = endpoint(service, "7811ff51-b439-4c95-901b-d03960998206", 192);
    settings_ = endpoint(service, "7811ff53-b439-4c95-901b-d03960998206", 320);
    if (!open_ || !session_ || !settings_) return false;
    NimBLEAdvertisementData advertisement, scan;
    advertisement.addServiceUUID(service->getUUID());
    scan.setName(name);
    auto* radio = NimBLEDevice::getAdvertising();
    if (!radio) return false;
    radio->setAdvertisementData(advertisement);
    radio->setScanResponseData(scan);
    radio->enableScanResponse(true);
    return radio->start();
  }

  uint32_t sessionId() const { return sessionId_.load(); }

  void disconnect() {
    const auto handle = handle_.load();
    if (server_ && handle != NoConnection) server_->disconnect(handle);
  }

  void expireIdleConnection(uint32_t now, uint32_t maxIdleMs) {
    if (sessionId() && now - connectedAt_.load() >= maxIdleMs) disconnect();
  }

 private:
  static constexpr uint16_t NoConnection = UINT16_MAX;
  NimBLEServer* server_ = nullptr;
  NimBLECharacteristic* open_ = nullptr;
  NimBLECharacteristic* session_ = nullptr;
  NimBLECharacteristic* settings_ = nullptr;
  Receiver receiver_ = nullptr;
  void* user_ = nullptr;
  std::atomic<uint16_t> handle_{NoConnection};
  std::atomic<uint32_t> sessionId_{0};
  std::atomic<uint32_t> connectedAt_{0};
  uint32_t connectionSerial_ = 0;

  NimBLECharacteristic* endpoint(NimBLEService* service, const char* uuid, uint16_t maximum) {
    auto* characteristic = service->createCharacteristic(uuid, NIMBLE_PROPERTY::READ | NIMBLE_PROPERTY::WRITE,
                                                          maximum);
    if (characteristic) characteristic->setCallbacks(this);
    return characteristic;
  }

  void onConnect(NimBLEServer* server, NimBLEConnInfo& peer) override {
    const auto handle = peer.getConnHandle();
    if (handle_.load() != NoConnection) {
      server->disconnect(handle);
      return;
    }
    if (++connectionSerial_ == 0) ++connectionSerial_;
    connectedAt_.store(millis());
    sessionId_.store(connectionSerial_);
    handle_.store(handle);
    session_->setValue(static_cast<const uint8_t*>(nullptr), 0);
    settings_->setValue(static_cast<const uint8_t*>(nullptr), 0);
    const uint8_t idle = 2;
    open_->setValue(&idle, 1);
  }

  void onDisconnect(NimBLEServer*, NimBLEConnInfo& peer, int) override {
    if (handle_.load() != peer.getConnHandle()) return;
    handle_.store(NoConnection);
    sessionId_.store(0);
  }

  void onWrite(NimBLECharacteristic* item, NimBLEConnInfo& peer) override {
    const auto value = item->getValue();
    const auto target = item == open_ ? Endpoint::Open : item == session_ ? Endpoint::Session : Endpoint::Settings;
    if (receiver_ && handle_.load() == peer.getConnHandle()) {
      receiver_(user_, target, sessionId(), value.data(), value.size(), *item);
    } else {
      item->setValue(static_cast<const uint8_t*>(nullptr), 0);
    }
  }
};

}  // namespace antam
