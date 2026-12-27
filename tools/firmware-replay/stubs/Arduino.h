#pragma once
#include <algorithm>
#include <cmath>
#include <cstdarg>
#include <cstdint>
#include <cstdlib>
#include <functional>
#include <cstring>
#include <string>
#include <utility>
#include <vector>
using byte = uint8_t;
using std::isnan;
using std::isfinite;
constexpr int HIGH = 1, LOW = 0, INPUT = 0, OUTPUT = 1, HEX = 16, ADC_11db = 3;
namespace fake {
inline unsigned long now = 1;
inline int adc = 4095, flame = HIGH, mqDigital = HIGH, wifi = 0;
inline float temperature = 25, humidity = 50;
inline int outputs[40]{};
inline bool connected = false, publishSucceeds = true;
inline bool networkTaskAllowed = false;
inline unsigned long connectDelay = 0;
inline std::function<void()> connectHook;
inline std::function<int(unsigned long)> flameSampler;
struct Message { std::string topic, body; bool retained; };
inline std::vector<Message> messages;
inline unsigned serialCalls=0, oledFrames=0;
}
inline unsigned long millis() { return fake::now; }
inline void delay(unsigned long n) { fake::now += n; }
inline void pinMode(int,int) {}
inline void analogReadResolution(int) {}
inline void analogSetPinAttenuation(int,int) {}
inline int analogRead(int) { return fake::adc; }
inline int digitalRead(int pin) { return pin == 23 ? (fake::flameSampler ? fake::flameSampler(fake::now) : fake::flame) : fake::mqDigital; }
inline void digitalWrite(int pin,int level) { fake::outputs[pin] = level; }
inline void configTime(int,int,const char*,const char*) {}
inline uint32_t esp_random() { static uint32_t n=0; return ++n; }
class String {
    std::string str;
public:
    String() = default;
    String(const char* s):str(s) {}
    String(uint32_t n, int radix) {
        char result[24];
        std::snprintf(result,sizeof(result),radix == 16 ? "%x" : "%u",n);
        str=result;
    }
    const char* c_str() const { return str.c_str(); }
    void reserve(size_t n) { str.reserve(n); }
    void operator+=(char c) { str += c; }
    bool operator==(const char* s) const { return str == s; }
    friend String operator+(const String& a, const String& b) { return String((a.str+b.str).c_str()); }
};
struct SerialStub {
    void begin(int) {}
    template<class... T> void printf(const char*,T...) { ++fake::serialCalls; }
    template<class... T> void println(T...) { ++fake::serialCalls; }
};
inline SerialStub Serial;
struct EspStub { uint64_t getEfuseMac() { return 1; } };
inline EspStub ESP;
