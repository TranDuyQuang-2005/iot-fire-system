#pragma once

#include <stdint.h>

namespace antam {

constexpr bool wifiScanCanStart(bool stationConnecting) {
  return !stationConnecting;
}

// Bound a lost SDK callback below both the BLE and SoftAP client polling windows.
constexpr uint32_t WifiScanEventDeadlineMs = 12000;

constexpr bool wifiScanWaiting(uint32_t now, uint32_t started, bool eventReceived) {
  return !eventReceived && uint32_t(now - started) < WifiScanEventDeadlineMs;
}

constexpr bool wifiScanOwnsRadio(bool queued, bool running) {
  return queued || running;
}

}  // namespace antam
