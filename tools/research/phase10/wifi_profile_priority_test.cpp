#include "wifi_profiles.h"
#include <assert.h>
#include <string.h>

using namespace antam;

static WifiProfile profile(const char* ssid, uint8_t priority, uint32_t lastSuccess) {
  WifiProfile saved{};
  strcpy(saved.ssid, ssid);
  strcpy(saved.password, "fixture-password");
  saved.priority = priority;
  saved.lastSuccessUtc = lastSuccess;
  return saved;
}

int main() {
  WifiProfiles profiles;
  uint8_t preferred, fallback;
  assert(profiles.put(profile("fixture-A", 9, 100), preferred));
  assert(profiles.put(profile("fixture-B", 4, 200), fallback));
  profiles.recent = fallback;
  assert(profiles.next(0) == preferred);
  assert(profiles.next(1U << preferred) == fallback);
  assert(profiles.next((1U << preferred) | (1U << fallback)) == NoProfile);
  uint8_t updated;
  assert(profiles.put(profile("fixture-A", 4, 300), updated) && updated == preferred);
  assert(profiles.count == 2);
  assert(profiles.next(0) == fallback);
  profiles.recent = NoProfile;
  assert(profiles.next(0) == preferred);
  assert(profiles.valid());
}
