#pragma once
#include "Arduino.h"
constexpr int DHT22=22;
struct DHT {
    DHT(int,int) {}
    void begin() {}
    float readTemperature() { return fake::temperature; }
    float readHumidity() { return fake::humidity; }
};
