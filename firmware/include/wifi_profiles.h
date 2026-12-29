#pragma once

#include <stddef.h>
#include <stdint.h>
#include <string.h>

namespace antam {

constexpr uint8_t WifiCapacity = 5;
constexpr uint8_t NoProfile = 0xff;

struct WifiProfile {
  char ssid[33];
  char password[65];
  uint8_t priority;
  uint32_t lastSuccessUtc;
};

inline bool credentialsValid(const char* ssid, const char* password) {
  const size_t ssidSize = strnlen(ssid, 33);
  const size_t keySize = strnlen(password, 65);
  if (!ssidSize || ssidSize > 32 || keySize > 64 || (keySize && keySize < 8)) return false;
  for (size_t i = 0; i < ssidSize; ++i) {
    if (static_cast<unsigned char>(ssid[i]) < 32 || ssid[i] == 127) return false;
  }
  for (size_t i = 0; i < keySize; ++i) {
    const char c = password[i];
    if (keySize == 64 && !((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f') ||
                           (c >= 'A' && c <= 'F'))) return false;
    if (static_cast<unsigned char>(c) < 32 || c == 127) return false;
  }
  return true;
}

struct WifiProfiles {
  uint32_t version = 1;
  uint8_t count = 0;
  uint8_t recent = NoProfile;
  WifiProfile entries[WifiCapacity]{};

  bool valid() const {
    if (version != 1 || count > WifiCapacity || (recent != NoProfile && recent >= count)) return false;
    for (uint8_t i = 0; i < count; ++i) {
      if (!credentialsValid(entries[i].ssid, entries[i].password) || entries[i].priority > 9 ||
          find(entries[i].ssid) != i) return false;
    }
    return true;
  }

  uint8_t find(const char* ssid) const {
    for (uint8_t i = 0; i < count; ++i) {
      if (strncmp(entries[i].ssid, ssid, sizeof(entries[i].ssid)) == 0) return i;
    }
    return NoProfile;
  }

  bool put(const WifiProfile& profile, uint8_t& index) {
    if (!credentialsValid(profile.ssid, profile.password) || profile.priority > 9) return false;
    index = find(profile.ssid);
    if (index == NoProfile) {
      if (count == WifiCapacity) return false;
      index = count++;
    }
    entries[index] = profile;
    return true;
  }

  bool remove(uint8_t index) {
    if (index >= count) return false;
    for (uint8_t i = index; i + 1 < count; ++i) entries[i] = entries[i + 1];
    entries[--count] = {};
    if (recent == index) recent = NoProfile;
    else if (recent != NoProfile && recent > index) --recent;
    return true;
  }

  uint8_t next(uint8_t tried) const {
    uint8_t chosen = NoProfile;
    for (uint8_t index = 0; index < count; ++index) {
      if (tried & (1U << index)) continue;
      if (chosen == NoProfile || entries[index].priority > entries[chosen].priority) {
        chosen = index;
      } else if (entries[index].priority == entries[chosen].priority &&
                 (index == recent || (chosen != recent &&
                  entries[index].lastSuccessUtc > entries[chosen].lastSuccessUtc))) {
        chosen = index;
      }
    }
    return chosen;
  }
};

inline bool deadlineReached(uint32_t now, uint32_t deadline) {
  return static_cast<int32_t>(now - deadline) >= 0;
}

}  // namespace antam
