#include "wifi_scan_schedule.h"

using antam::wifiScanCanStart;
using antam::wifiScanOwnsRadio;

static_assert(!wifiScanCanStart(true), "An in-flight association prevents scan start");
static_assert(wifiScanCanStart(false), "A queued scan starts once association settles");
static_assert(wifiScanOwnsRadio(true, false), "A new association must not overtake a queued scan");
static_assert(wifiScanOwnsRadio(false, true), "A new association waits for a running scan");
static_assert(!wifiScanOwnsRadio(false, false), "Saved network retry resumes after the scan");

int main() {}
