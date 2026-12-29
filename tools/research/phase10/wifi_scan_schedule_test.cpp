#include "wifi_scan_schedule.h"

using antam::wifiScanCanStart;
using antam::wifiScanOwnsRadio;

static_assert(!wifiScanCanStart(true), "An in-flight association prevents scan start");
static_assert(wifiScanCanStart(false), "A queued scan starts once association settles");
static_assert(wifiScanOwnsRadio(true, false), "A new association must not overtake a queued scan");
static_assert(wifiScanOwnsRadio(false, true), "A new association waits for a running scan");
static_assert(!wifiScanOwnsRadio(false, false), "Saved network retry resumes after the scan");

static_assert(antam::wifiScanWaiting(2412, 0, false), "Arduino polling timeout alone must not end an SDK scan");
static_assert(!antam::wifiScanWaiting(3200, 0, true), "SDK completion settles the scan even after the old timeout");
static_assert(!antam::wifiScanWaiting(12000, 0, false), "A missing event cannot hold the radio indefinitely");
static_assert(antam::wifiScanWaiting(20, UINT32_MAX - 10, false), "Scan deadlines work across the millisecond rollover");

int main() {}
