#pragma once

#include "WiFi.h"

namespace antam {

struct WifiSetupDisplay {
    char title[23];
    char accessKey[17];
    char proof[25];
};

// The replay scenario supplies the link state. Provisioning and RF have separate tests.
class WifiConnectivity {
public:
    void prepare() {}
    void begin(const char*, const char*, const char*, bool) {}
    void tick(bool) {}
    void setPermitted(bool) {}
    bool display(WifiSetupDisplay&) const { return false; }
    bool stationReady() const { return WiFi.status() == WL_CONNECTED; }
};

}
