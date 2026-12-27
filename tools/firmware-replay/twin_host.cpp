#include "Arduino.h"
#include <ArduinoJson.h>
#include <ctime>
#include <iostream>
#include <stdexcept>

namespace fake {
inline time_t baseEpoch=1800000000;
inline time_t twinClock(time_t*) { return baseEpoch+now/1000; }
}
#define time fake::twinClock
#include "main.cpp"
#undef time

namespace {
std::string encode(const std::vector<uint8_t>& bytes) {
    static const char alphabet[]="0123456789abcdef";
    std::string hex;
    for (auto value:bytes) { hex+=alphabet[value>>4]; hex+=alphabet[value&15]; }
    return hex;
}
std::vector<uint8_t> decode(const std::string& hex) {
    if (hex.size()%2 || hex.find_first_not_of("0123456789abcdef")!=std::string::npos)
        throw std::runtime_error("bad simulated NVS record");
    std::vector<uint8_t> result;
    for(size_t i=0;i<hex.size();i+=2)
        result.push_back(static_cast<uint8_t>(std::stoul(hex.substr(i,2),nullptr,16)));
    return result;
}
void copyMessage(JsonArray messages,const char* topic,const std::string& body) {
    JsonDocument data;
    if(deserializeJson(data,body)) return;
    auto entry=messages.add<JsonObject>();
    std::string name=topic;
    entry["channel"]=name.substr(name.find_last_of('/')+1);
    entry["payload"]=data.as<JsonObjectConst>();
}
void sampleInput(JsonObjectConst change) {
    if (change["temperature"].is<float>() || change["temperature"].isNull() && change.containsKey("temperature"))
        fake::temperature=change["temperature"].isNull()?NAN:change["temperature"].as<float>();
    if (change["humidity"].is<float>() || change["humidity"].isNull() && change.containsKey("humidity"))
        fake::humidity=change["humidity"].isNull()?NAN:change["humidity"].as<float>();
    fake::adc=change["adc"]|fake::adc;
    fake::flame=(change["flame"]|(fake::flame==LOW))?LOW:HIGH;
    fake::connected=change["wifi"]|fake::connected;
    fake::wifi=fake::connected?WL_CONNECTED:0;
    fake::publishSucceeds=change["publishSucceeds"]|fake::publishSucceeds;
    fake::nvsWritable=!(change["storageFault"]|!fake::nvsWritable);
}
void run(JsonDocument& spec,JsonDocument& output) {
    const std::string id=spec["deviceId"]|std::string();
    if(id.rfind("SIM-",0)!=0) throw std::runtime_error("simulated device namespace required");
    const unsigned long horizon=spec["untilMs"]|0UL;
    const unsigned long offset=spec["offsetMs"]|0UL;
    fake::baseEpoch+=offset/1000;
    for (auto item:spec["nvs"].as<JsonObjectConst>())
        fake::nvs[item.key().c_str()]=decode(item.value().as<std::string>());
    fake::now=1;
    fake::connected=true;
    auto steps=spec["steps"].as<JsonArrayConst>();
    size_t index=0;
    bool environmentalSamplingPaused=false;
    auto frames=output["frames"].to<JsonArray>();
    setup();
    // Reproducible unique boot token per scenario segment, independent of host RNG.
    snprintf(bootId,sizeof(bootId),"%08lx%08lx",offset,1UL);
    durableStore.open();
    // Clock/task dispatch is a harness concern; the called handlers and state are production code.
    for(unsigned long t=1;t<=horizon;) {
        fake::now=std::max(t,fake::now);
        bool tag=false;
        while(index<steps.size() && (steps[index]["atMs"]|0UL)<=t) {
            auto action=steps[index++].as<JsonObjectConst>();
            sampleInput(action); tag=true;
            environmentalSamplingPaused=action["pauseEnvironmentalSampling"]|environmentalSamplingPaused;
            if (const char* cmd=action["command"]|static_cast<const char*>(nullptr)) {
                JsonDocument message;
                message["commandId"]=action["commandId"]|std::string("phase1a-"+std::to_string(index));
                message["command"]=cmd;
                message["bootId"]=bootId;
                message["expiresAt"]=fake::twinClock(nullptr)+(action["ttlSeconds"]|15);
                message["verifiedOnSite"]=action["verifiedOnSite"]|false;
                std::string payload; serializeJson(message,payload);
                mqttCallback(const_cast<char*>(MQTT_COMMAND_TOPIC),reinterpret_cast<byte*>(&payload[0]),payload.size());
            }
        }
        const auto before=systemState;
        const auto oldOutputs=actuators;
        serviceStorage();
        // Simulate environmental sample delivery stopping while the local flame tick still runs.
        if(environmentalSamplingPaused) previousSensorAt=fake::now;
        loop();
        serviceStorage();
        serviceNetwork();
        const bool emit=tag || before!=systemState || oldOutputs.fanOn!=actuators.fanOn ||
          oldOutputs.pumpOn!=actuators.pumpOn || oldOutputs.buzzerOn!=actuators.buzzerOn || !fake::messages.empty() || t==1;
        if(emit) {
            auto f=frames.add<JsonObject>();
            f["atMs"]=offset+fake::now;
            f["before"]=stateToString(before); f["after"]=stateToString(systemState);
            f["mode"]=modeToString(systemMode);
            f["sensor"]["temperature"]=sensors.temperature;
            f["sensor"]["humidity"]=sensors.humidity;
            f["sensor"]["adc"]=sensors.mq2Analog;
            f["sensor"]["dhtOk"]=sensors.dhtOk;
            f["sensor"]["environmentalSamplingPaused"]=environmentalSamplingPaused;
            if(hasDhtSample) {
                f["sensor"]["dhtAgeMs"]=fake::now-lastDhtSampleAt;
                f["sensor"]["dhtFresh"]=fake::now-lastDhtSampleAt<=SENSOR_FRESHNESS_MS;
            }
            f["sensor"]["rate"]=sensors.temperatureRate;
            f["guard"]["gas"]=sensors.gasDetected; f["guard"]["smokeCritical"]=sensors.smokeCritical;
            f["guard"]["flame"]=sensors.flameDetected; f["guard"]["flameConfirmed"]=sensors.flameConfirmed;
            f["guard"]["risk"]=isHighRiskCondition(); f["guard"]["canReset"]=canResetAfterFire();
            f["guard"]["resetPending"]=resetRequested; f["guard"]["recoveredPumpFence"]=pumpRebootHold;
            f["timer"]["stateEnteredAt"]=stateEnteredAt; f["timer"]["pumpStartedAt"]=pumpStartedAt;
            f["timer"]["flameFirstDetectedAt"]=flameFirstDetectedAt; f["timer"]["highRiskStartedAt"]=highRiskStartedAt;
            f["timer"]["flameClearStartedAt"]=flameClearStartedAt;
            f["output"]["fan"]=actuators.fanOn; f["output"]["pump"]=actuators.pumpOn;
            f["output"]["buzzer"]=actuators.buzzerOn; f["output"]["red"]=actuators.redLedOn;
            f["output"]["green"]=actuators.greenLedOn; f["output"]["pumpLimited"]=pumpSafetyLatchedOff;
            if(pumpLimitReason) f["output"]["limitReason"]=pumpLimitReason;
            f["network"]=fake::connected;
            f["epoch"]=durableStore.status().epoch;
            auto messages=f["frames"].to<JsonArray>();
            for(auto& frame:fake::messages) {
                copyMessage(messages,frame.topic.c_str(),frame.body);
                if(frame.topic==MQTT_EVENT_TOPIC && (spec["ackEvents"]|true)) {
                    JsonDocument event; deserializeJson(event,frame.body);
                    std::string ack=event["sourceEventId"]|std::string();
                    mqttCallback(const_cast<char*>(MQTT_EVENT_ACK_TOPIC),reinterpret_cast<byte*>(&ack[0]),ack.size());
                }
            }
        }
        fake::messages.clear();
        if(t==horizon) break;
        t=std::min(horizon,t+LOCAL_TICK_MS);
    }
    auto nvs=output["nvs"].to<JsonObject>();
    for(const auto& entry:fake::nvs) nvs[entry.first]=encode(entry.second);
    output["writes"]=fake::nvsWrites;
}
}

int main() {
    try {
        JsonDocument input,output;
        if(deserializeJson(input,std::cin)) throw std::runtime_error("expected a JSON segment");
        run(input,output);
        serializeJson(output,std::cout);
        std::cout << '\n';
    } catch(const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
