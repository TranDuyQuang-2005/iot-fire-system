#pragma once
#include "Arduino.h"
constexpr int WL_CONNECTED=3, WIFI_STA=1;
namespace fake { inline int mqttAvailableBytes = 0; }
struct Client {
    virtual int available() { return fake::mqttAvailableBytes; }
    void stop() { fake::connected = false; }
};
struct WiFiClient : Client {};
struct WiFiStub {
    int status() { return fake::wifi; }
    void mode(int) {}
    void begin(const char*,const char*) {}
    int RSSI() { return -45; }
};
inline WiFiStub WiFi;
