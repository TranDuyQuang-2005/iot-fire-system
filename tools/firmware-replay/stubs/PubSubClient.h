#pragma once
#include "Arduino.h"
struct Client;
struct PubSubClient {
    using Callback=void(*)(char*,byte*,unsigned);
    Callback receive=nullptr;
    explicit PubSubClient(Client&) {}
    void setServer(const char*,int) {}
    void setSocketTimeout(int) {}
    void setCallback(Callback callback) { receive=callback; }
    void setBufferSize(int) {}
    bool connected() const { return fake::connected; }
    bool connect(const char*,const char*,const char*) {
        if (fake::connectHook) fake::connectHook();
        delay(fake::connectDelay);
        return fake::connected;
    }
    int state() { return fake::connected ? 0 : -2; }
    bool subscribe(const char*) { return fake::connected; }
    void loop() {}
    bool publish(const char* topic,const char* body,bool retain) {
        return write(topic,body,strlen(body),retain);
    }
    bool publish(const char* topic,const uint8_t* body,unsigned size) {
        return write(topic,reinterpret_cast<const char*>(body),size,false);
    }
    bool write(const char* topic,const char* body,size_t size,bool retain) {
        if (!fake::publishSucceeds || !fake::connected) return false;
        fake::messages.push_back({topic,std::string(body,size),retain});
        return true;
    }
};
