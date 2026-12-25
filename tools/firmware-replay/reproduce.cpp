#include "Arduino.h"
#include <ArduinoJson.h>
#include <iostream>
template<class Json>
auto deserializeJson(Json& document, const String& body) {
    return ArduinoJson::deserializeJson(document,body.c_str());
}
#include "main.cpp"

void observe(bool found,const char* id,const char* detail) {
    std::cout << id << " " << (found ? "REPRODUCED" : "NOT_REPRODUCED") << " " << detail << '\n';
}
void resetLegacy() {
    fake::now=1; fake::adc=4095; fake::flame=HIGH; fake::temperature=25; fake::humidity=50;
    fake::wifi=0; fake::connected=true; fake::publishSucceeds=true; fake::messages.clear();
    sensors=SensorSnapshot{}; actuators=ActuatorState{}; systemState=previousState=SystemState::NORMAL;
    systemMode=SystemMode::MANUAL; resetRequested=false; pumpSafetyLatchedOff=false;
    manualFanRequest=manualPumpRequest=manualBuzzerRequest=manualBuzzerOverride=false;
    stateEnteredAt=pumpStartedAt=flameFirstDetectedAt=flameClearStartedAt=highRiskStartedAt=0;
    previousTemperature=NAN; previousTemperatureAt=0;
}
int main() {
    resetLegacy();
    manualPumpRequest=true; pumpOn(); fake::now=2000; setState(SystemState::FIRE); applyActuators();
    fake::now=4000; sensors.flameDetected=true; evaluateStateMachine(); applyActuators();
    fake::now=40000; applyActuators();
    observe(systemState==SystemState::SUPPRESSING && actuators.pumpOn && pumpStartedAt==0,"F01","continuous pump misses cutoff");

    resetLegacy(); setState(SystemState::FIRE); applyActuators(); fake::now=30001; applyActuators();
    observe(systemState==SystemState::FIRE && !actuators.pumpOn && pumpSafetyLatchedOff,"F02","pump cutoff with FIRE retained");

    resetLegacy(); fake::now=2000; readSensors(); fake::flame=LOW; fake::now=4000; readSensors(); evaluateStateMachine();
    fake::flame=HIGH; fake::now=6000; readSensors(); evaluateStateMachine();
    observe(systemState==SystemState::NORMAL,"F03","stable active from 3400 to 4600 appears in one 2-second sample");

    resetLegacy(); fake::connected=false; fake::wifi=WL_CONNECTED; fake::connectDelay=8000; fake::now=10000;
    loop();
    observe(fake::now>=18000 && previousTemperatureAt>=18000,"F04","8 seconds injected in synchronous connect before sensor read");

    resetLegacy(); fake::connected=false; publishStateTransitionEvent();
    setState(SystemState::FIRE); publishStateTransitionEvent();
    setState(SystemState::POST_FIRE); publishStateTransitionEvent();
    fake::connected=true; publishStateTransitionEvent();
    observe(fake::messages.empty(),"F05","FIRE and cleared event lost offline");

    resetLegacy(); fake::now=10000; setState(SystemState::POST_FIRE);
    flameClearStartedAt=1000; highRiskStartedAt=1000; resetRequested=true;
    evaluateStateMachine(); fake::now=12000; sensors.dhtOk=true; sensors.smokeCritical=true; sensors.temperatureRate=1;
    evaluateStateMachine();
    observe(systemState==SystemState::FIRE,"F06","old risk timer confirms new incident");

    resetLegacy(); fake::now=10000; setState(SystemState::POST_FIRE); flameClearStartedAt=1000;
    handleCommand(R"({"commandId":"fixture","command":"FAN_ON"})"); applyActuators();
    observe(!actuators.fanOn && !fake::messages.empty() && fake::messages.back().body.find("ACKNOWLEDGED")!=std::string::npos,"F09","ACK with output still off");

    resetLegacy(); fake::now=10000; manualPumpRequest=true; setState(SystemState::POST_FIRE);
    flameClearStartedAt=1000; resetRequested=true; evaluateStateMachine(); applyActuators();
    observe(actuators.pumpOn,"F10","old manual request reactivates on reset");

    resetLegacy(); fake::now=10000; setState(SystemState::POST_FIRE); flameClearStartedAt=1000;
    sensors.gasDetected=true; sensors.dhtOk=false;
    handleCommand(R"({"commandId":"fixture","command":"RESET_ALARM"})"); evaluateStateMachine();
    observe(systemState==SystemState::NORMAL,"F11","gas active and DHT invalid still reset");

    resetLegacy(); fake::temperature=NAN; readSensors(); publishTelemetry();
    observe(!sensors.dhtOk && fake::messages.back().body.find("\"temperatureRate\":0")!=std::string::npos,"F12","invalid temperature rate is emitted as 0");
    observe(fake::messages.back().retained,"N01","three-argument char-buffer publish selects retain overload");

    resetLegacy(); fake::now=1000; setState(SystemState::WARNING); manualBuzzerOverride=true;
    applyActuators(); bool first=actuators.redLedOn;
    fake::now=2000; applyActuators();
    observe(actuators.redLedOn==first,"F14","WARNING LED stops changing under override");

    resetLegacy(); fake::now=2000; setState(SystemState::NORMAL); publishStateTransitionEvent();
    setState(SystemState::SUPPRESSING); pumpSafetyLatchedOff=true; applyActuators(); publishStateTransitionEvent();
    observe(!actuators.pumpOn && !fake::messages.empty() && fake::messages.back().body.find("Pump active")!=std::string::npos,"F15","event asserts pump active while GPIO output off");
}
