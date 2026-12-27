#pragma once
constexpr int SH110X_WHITE=1;
struct Adafruit_SH1106G {
    template<class... T> Adafruit_SH1106G(T...) {}
    bool begin(int,bool) { return true; }
    void clearDisplay() {}
    void setTextColor(int) {}
    void setTextSize(int) {}
    void setCursor(int,int) {}
    void display() { ++fake::oledFrames; }
    size_t write(const uint8_t*, size_t length) { return length; }
    template<class... T> void print(T...) {}
    template<class... T> void println(T...) {}
};
