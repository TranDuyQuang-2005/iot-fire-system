#pragma once

#include <stdint.h>
#include "wifi_profiles.h"

namespace antam {

// All time values are local monotonic milliseconds. They are never stored in NVS.
class ProvisioningPolicy {
 public:
  static constexpr uint32_t SessionMs = 300000;
  static constexpr uint32_t CooldownMs = 120000;
  static constexpr uint8_t MaxFailedProofs = 5;
  static constexpr uint8_t MaxHandshakeWrites = MaxFailedProofs * 2;

  enum class Owner : uint8_t { None, Portal, Bluetooth, Serial };

  void tick(uint32_t now) {
    if (cooling_ && deadlineReached(now, nextOpen_)) cooling_ = false;
  }

  bool mayOpen(uint32_t now, bool safe) const {
    return safe && !active_ && (!cooling_ || deadlineReached(now, nextOpen_));
  }

  bool mayOpenAutomatically(uint32_t now, bool safe, bool stationReady, bool exhausted) const {
    return !stationReady && exhausted && mayOpen(now, safe);
  }

  void opened(uint32_t now) {
    active_ = true;
    expires_ = now + SessionMs;
    proofFailures_ = 0;
    handshakeWrites_ = 0;
    owner_ = Owner::None;
  }

  void closed(uint32_t now) {
    active_ = false;
    cooling_ = true;
    nextOpen_ = now + CooldownMs;
    owner_ = Owner::None;
  }

  bool available(uint32_t now, bool safe) const {
    return active_ && safe && proofFailures_ < MaxFailedProofs && !deadlineReached(now, expires_);
  }

  bool mayUse(uint32_t now, bool safe, Owner candidate) const {
    if (!available(now, safe)) return false;
    return owner_ == Owner::None || owner_ == candidate;
  }

  bool authorize(uint32_t now, bool safe, Owner candidate) {
    if (!mayUse(now, safe, candidate)) return false;
    owner_ = candidate;
    return true;
  }

  bool beginHandshake(uint32_t now, bool safe) {
    if (!mayUse(now, safe, Owner::Bluetooth) || handshakeWrites_ >= MaxHandshakeWrites) return false;
    ++handshakeWrites_;
    return true;
  }

  void rejectedProof() {
    if (active_ && proofFailures_ < MaxFailedProofs) ++proofFailures_;
  }

  Owner owner() const { return owner_; }

 private:
  uint32_t expires_ = 0;
  uint32_t nextOpen_ = 0;
  uint8_t proofFailures_ = 0;
  uint8_t handshakeWrites_ = 0;
  bool active_ = false;
  bool cooling_ = false;
  Owner owner_ = Owner::None;
};

}  // namespace antam
