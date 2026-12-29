#pragma once

namespace antam {

constexpr bool wifiScanCanStart(bool stationConnecting) {
  return !stationConnecting;
}

constexpr bool wifiScanOwnsRadio(bool queued, bool running) {
  return queued || running;
}

}  // namespace antam
