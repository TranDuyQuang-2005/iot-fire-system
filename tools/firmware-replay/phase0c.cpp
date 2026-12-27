#include "Arduino.h"
#include <ArduinoJson.h>
#include <ctime>
#include <iostream>
#include <stdexcept>

namespace fake {
inline time_t epoch=1800000000;
inline time_t wallClock(time_t*) { return epoch ? epoch+now/1000 : 0; }
}
#define time fake::wallClock
#include "main.cpp"
#undef time

void check(bool condition, const char* test) {
    if (!condition) throw std::runtime_error(test);
    std::cout << "PASS " << test << '\n';
}
void startStorage() {
    durableStore=DurableStore{};
    durableStore.open();
    auto status=durableStore.status();
    xQueueOverwrite(storageHealthQueue,&status);
    readStorageStatus();
}
void sampleAt(unsigned long now) {
    fake::now=now;
    serviceStorage();
    loop();
    serviceStorage();
}
void resetDevice() {
    sensors=SensorSnapshot{}; actuators=ActuatorState{};
    systemState=previousState=SystemState::NORMAL; systemMode=SystemMode::AUTO;
    resetRequested=manualFanRequest=manualPumpRequest=manualBuzzerRequest=manualBuzzerOverride=false;
    pumpSafetyLatchedOff=pumpRebootHold=pumpFenceWanted=pumpClockRunning=storageInitialized=false;
    pendingManualPump=localTickStarted=hasDhtSample=temperatureRateValid=false;
    pumpFenceRevision=committedFenceRevision=0;
    pumpLimitReason=nullptr;
    localStorage={};
    pumpStartedAt=flameClearStartedAt=flameFirstDetectedAt=stateEnteredAt=highRiskStartedAt=0;
    previousTemperatureAt=lastDhtSampleAt=0; previousTemperature=NAN;
    pendingResetId[0]=pendingPumpId[0]=acknowledgedEvent[0]=attemptedEvent[0]=0;
    for(auto& value:lastCommandId) value[0]=0;
    commandCacheIndex=0;
    setup();
    startStorage();
}
std::string command(const char* id,const char* name,bool verified=true,long ttl=15) {
    JsonDocument doc;
    doc["commandId"]=id; doc["command"]=name; doc["verifiedOnSite"]=verified;
    doc["bootId"]=bootId; doc["expiresAt"]=fake::wallClock(nullptr)+ttl;
    std::string request; serializeJson(doc,request);
    handleCommand(String(request.c_str()));
    WireFrame response{};
    return xQueueReceive(responseQueue,&response,0)==pdPASS ? response.payload : "";
}
void outbox() {
    fake::nvs.clear();
    DurableStore start;
    start.open();
    DurableAlarm alarm{};
    snprintf(alarm.id,sizeof(alarm.id),"%s","ESP32_001:boot:1");
    auto initial=fake::nvsWrites;
    check(start.enqueue(alarm),"F05 atomic record append");
    check(fake::nvsWrites-initial==1,"F05 one NVS write per durable append");
    fake::nvsWritable=false;
    check(!start.acknowledge(alarm.id),"F05 failed erase retains ACKed head for retry");
    snprintf(alarm.id,sizeof(alarm.id),"%s","ESP32_001:boot:2");
    check(!start.enqueue(alarm),"F05 simulated interrupted write does not publish");
    fake::nvsWritable=true;
    DurableStore recovered;
    recovered.open();
    check(recovered.head() && strcmp(recovered.head()->id,"ESP32_001:boot:1")==0,"F05 reboot before ACK recovers stable ID");
    check(!recovered.acknowledge("ESP32_002:boot:1"),"F05 wrong-device ACK rejected");
    check(!recovered.acknowledge(alarm.id),"F05 out-of-order ACK rejected");
    check(recovered.acknowledge("ESP32_001:boot:1") && !recovered.acknowledge("ESP32_001:boot:1"),"F05 duplicate ACK idempotent");
    DurableStore reboot;
    reboot.open();
    check(reboot.head()==nullptr,"F05 reboot after ACK does not resend");
    for(unsigned i=0;i<DURABLE_CAPACITY;++i) {
        snprintf(alarm.id,sizeof(alarm.id),"ESP32_001:boot:%u",i+1);
        if(!reboot.enqueue(alarm)) throw std::runtime_error("unexpected capacity");
    }
    check(reboot.status().full && !reboot.enqueue(alarm) && strcmp(reboot.head()->id,"ESP32_001:boot:1")==0,
          "F05 full queue preserves committed history");
    fake::nvs["ev00"][0]^=1;
    DurableStore damaged;
    damaged.open();
    check(damaged.status().corrupt==1 && damaged.head() &&
          strcmp(damaged.head()->id,"ESP32_001:boot:2")==0,"F05 corrupt slot quarantined and later records recover");
    std::cout << "MEASURE outbox-record-bytes " << sizeof(DurableAlarm)
              << " host-store-bytes " << sizeof(DurableStore) << '\n';
}
void pumpAndReset() {
    fake::nvs.clear(); fake::now=1; resetDevice();
    setState(SystemState::FIRE);
    fake::flame=LOW;
    applyActuators();
    check(!actuators.pumpOn,"F02 must persist fence before energizing");
    sampleAt(20);
    check(actuators.pumpOn && fake::nvs.count("pump"),"F02 starts after durable fence");
    auto started=pumpStartedAt;
    fake::connected=false;
    sampleAt(started+3500);
    check(systemState==SystemState::SUPPRESSING && actuators.pumpOn && pumpStartedAt==started,
          "F02 transition to SUPPRESSING preserves runtime origin");
    fake::now=started+29999; applyActuators();
    check(actuators.pumpOn,"F02 permits 29999 ms offline");
    fake::now=started+30000; applyActuators();
    check(!actuators.pumpOn && systemState!=SystemState::NORMAL,"F02 cutoff at 30000 keeps alarm");
    check(command("late","PUMP_ON").find("REJECTED")!=std::string::npos &&
          command("late","PUMP_ON").find("REJECTED")!=std::string::npos,
          "F02 duplicate manual request cannot rearm");
    fake::now=1; resetDevice();
    check(pumpRebootHold && pumpSafetyLatchedOff && !actuators.pumpOn && systemState==SystemState::FIRE,
          "F02 reboot preserves protection and unresolved alarm");
    fake::flame=LOW;
    sampleAt(1000);
    sampleAt(3000);
    check(systemState==SystemState::SUPPRESSING && !actuators.pumpOn,"F02 suppression on reboot remains pump OFF");
    fake::flame=HIGH; sampleAt(5000); sampleAt(9000);
    check(systemState==SystemState::POST_FIRE && !actuators.pumpOn,"F02 output independent of incident state");
    check(command("noconfirm","RESET_ALARM",false).find("RESET_VERIFICATION_REQUIRED")!=std::string::npos,
          "F11 on-site confirmation required");
    sensors.flameDetected=true;
    check(command("stillfire","RESET_ALARM").find("RESET_FLAME_ACTIVE")!=std::string::npos,"F11 raw flame blocks reset");
    sensors.flameDetected=false; sensors.smokeCritical=true;
    check(command("smoke","RESET_ALARM").find("RESET_SMOKE_OR_GAS")!=std::string::npos,"F11 smoke blocks reset");
    sensors.smokeCritical=false; sensors.gasDetected=true;
    check(command("gas","RESET_ALARM").find("RESET_SMOKE_OR_GAS")!=std::string::npos,"F11 gas blocks reset");
    sensors.gasDetected=false; sensors.dhtOk=false;
    check(command("dht","RESET_ALARM").find("RESET_DHT_INVALID")!=std::string::npos,"F11 invalid DHT blocks reset");
    sensors.dhtOk=true; lastDhtSampleAt=1;
    check(command("stale","RESET_ALARM").find("RESET_DHT_STALE")!=std::string::npos,"F11 stale DHT blocks reset");
    lastDhtSampleAt=fake::now;
    check(command("late-reset","RESET_ALARM",true,-1).find("COMMAND_EXPIRED")!=std::string::npos,"F11 expired reset rejected");
    check(command("verified","RESET_ALARM").empty() && resetRequested,"F11 accepted only as pending until fresh read");
    check(command("verified","RESET_ALARM").empty() && resetRequested,"F11 duplicate pending command is not reapplied");
    sampleAt(11000);
    WireFrame reply{};
    check(xQueueReceive(responseQueue,&reply,0)==pdPASS && strstr(reply.payload,"APPLIED") &&
          systemState==SystemState::NORMAL,"F11 reset applied after a fresh sample");
    fake::flame=LOW;
    sampleAt(11100); sampleAt(12200); sampleAt(12300); sampleAt(12350);
    check(systemState==SystemState::FIRE && actuators.pumpOn,"F02 new incident can arm after verified recovery");
}

void reignitionCancelsPendingReset() {
    fake::nvs.clear();
    fake::now=1;
    fake::flame=HIGH;
    resetDevice();
    sampleAt(100);
    setState(SystemState::POST_FIRE);
    flameClearStartedAt=100;
    sampleAt(4500);
    check(command("reignite","RESET_ALARM").empty() && resetRequested,
          "F11 verified reset awaits a new environment sample");
    fake::flame=LOW;
    sampleAt(4600);
    sampleAt(5750);
    WireFrame response{};
    check(systemState==SystemState::FIRE && !resetRequested,
          "F11 confirmed reignition cancels pending reset and wins priority");
    check(xQueueReceive(responseQueue,&response,0)==pdPASS &&
          strstr(response.payload,"RESET_FLAME_ACTIVE"),"F11 reignition reports the flame rejection");
}

int main() {
    try {
        fake::mqttAvailableBytes=0;
        const auto initialTicks=fake::delayedTaskTicks;
        check(secureWifiClient.available()==0 && fake::delayedTaskTicks==initialTicks+1,
              "MQTT empty TLS poll blocks one scheduler tick");
        fake::mqttAvailableBytes=2;
        check(secureWifiClient.available()==2 && fake::delayedTaskTicks==initialTicks+1,
              "MQTT ready TLS poll preserves readable bytes");
        outbox(); pumpAndReset(); reignitionCancelsPendingReset();
    }
    catch(const std::exception& e) { std::cerr << "FAIL " << e.what() << '\n'; return 1; }
}
