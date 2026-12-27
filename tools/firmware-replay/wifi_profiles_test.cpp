#include "../../firmware/include/wifi_profiles.h"
#include <assert.h>
#include <stdio.h>

using namespace antam;

WifiProfile fixture(const char* ssid, uint8_t priority, uint32_t time) {
  WifiProfile profile{};
  snprintf(profile.ssid, sizeof(profile.ssid), "%s", ssid);
  snprintf(profile.password, sizeof(profile.password), "fixture-only");
  profile.priority = priority;
  profile.lastSuccessUtc = time;
  return profile;
}

int main() {
  WifiProfiles book;
  uint8_t index;
  assert(book.valid() && book.next(0) == NoProfile);
  assert(book.put(fixture("home", 2, 1), index) && index == 0);
  assert(book.put(fixture("campus", 9, 2), index) && index == 1);
  assert(book.put(fixture("hotspot", 9, 3), index) && index == 2);
  assert(book.next(0) == 2);
  book.recent = 0;
  assert(book.next(0) == 0);
  assert(book.next(1 << 0) == 2);
  assert(book.next((1 << 0) | (1 << 2)) == 1);
  assert(book.next((1 << 0) | (1 << 1) | (1 << 2)) == NoProfile);
  assert(book.put(fixture("lab", 1, 4), index) && index == 3);
  assert(book.put(fixture("guest", 0, 5), index) && index == 4);
  assert(!book.put(fixture("over capacity", 0, 6), index) && book.count == WifiCapacity);
  assert(book.put(fixture("home", 4, 7), index) && index == 0 && book.count == WifiCapacity);

  const auto before = book;
  auto candidate = book;
  assert(candidate.remove(0) && candidate.recent == NoProfile);
  assert(candidate.next(0) == 1 && candidate.valid());
  assert(before.count == WifiCapacity && before.recent == 0 && book.find("home") == 0);
  book.recent = 3;
  assert(book.remove(0) && book.recent == 2);
  assert(book.remove(2) && book.recent == NoProfile && book.valid());
  assert(!book.remove(4));

  auto invalid = book;
  invalid.version = 2;
  assert(!invalid.valid());
  invalid = book;
  invalid.entries[1] = invalid.entries[0];
  assert(!invalid.valid());
  assert(!credentialsValid("test", "short"));
  assert(!credentialsValid("line\nbreak", ""));
  assert(credentialsValid("ordinary-24G", ""));
  assert(credentialsValid("ordinary-24G", "abcdefgh"));
  assert(!deadlineReached(0xfffffff0, 9) && deadlineReached(9, 9));
  puts("PASS profile capacity, updates, reordering, failure isolation, validation and millis rollover");
}
