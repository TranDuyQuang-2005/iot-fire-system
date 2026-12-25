#include "Arduino.h"
#include <ArduinoJson.h>
#include <iostream>
#include <condition_variable>
#include <thread>
#include <sstream>
#include <stdexcept>
#include "main.cpp"

namespace {
unsigned passed = 0;
void require(bool ok,const char* message) {
    if (!ok) throw std::runtime_error(message);
}
void check(const char* id,bool ok,const char* message) {
    require(ok,message);
    ++passed;
    std::cout << "PASS " << id << ' ' << message << '\n';
}

void resetEngine() {
    fake::flameSampler={}; fake::connectHook={}; fake::connectDelay=0;
    fake::now=1; fake::adc=4095; fake::flame=HIGH; fake::temperature=25; fake::humidity=50;
    fake::connected=true; fake::wifi=WL_CONNECTED; fake::publishSucceeds=true; fake::messages.clear();
    sensors=SensorSnapshot{}; actuators=ActuatorState{};
    systemState=previousState=SystemState::NORMAL;
    systemMode=SystemMode::AUTO;
    manualFanRequest=manualPumpRequest=manualBuzzerRequest=manualBuzzerOverride=false;
    resetRequested=pumpSafetyLatchedOff=pumpClockRunning=temperatureRateValid=false;
    hasDhtSample=false; pumpLimitReason=nullptr;
    stateEnteredAt=pumpStartedAt=flameFirstDetectedAt=flameClearStartedAt=highRiskStartedAt=0;
    previousTemperatureAt=lastDhtSampleAt=lastFlameReadAt=lastLocalTickAt=previousSensorAt=0;
    previousWarningBlinkAt=previousGreenBlinkAt=0;
    previousTemperature=NAN;
    localTickStarted=false;
    warningBlinkState=greenBlinkState=false;
    transportStatus={};
    acknowledgedEvent[0]=attemptedEvent[0]='\0'; lastEventAttemptAt=0; disconnectGeneration=0; droppedEvents=0;
    std::memset(lastCommandId,0,sizeof(lastCommandId));
    pendingResetId[0]=0;
    InboundCommand command{};
    while (xQueueReceive(commandQueue,&command,0)==pdPASS) {}
    WireFrame frame{};
    while (xQueueReceive(responseQueue,&frame,0)==pdPASS) {}
    while (xQueueReceive(telemetryQueue,&frame,0)==pdPASS) {}
    AlarmEvent alarm{};
    while (xQueueReceive(eventQueue,&alarm,0)==pdPASS) {}
    TransportStatus transport{};
    while (xQueueReceive(networkStatusQueue,&transport,0)==pdPASS) {}
}

void setGoodInputs(float temp=25, int adc=4095) {
    fake::temperature=temp;
    fake::humidity=50;
    fake::adc=adc;
    readSensors();
}

void sample(float temp,int adc,unsigned long at) {
    fake::now=at;
    setGoodInputs(temp,adc);
    evaluateStateMachine();
    applyActuators();
}

std::string command(const char* id,const char* name) {
    std::string body = std::string("{\"commandId\":\"")+id+"\",\"command\":\""+name+"\"}";
    require(body.size()<sizeof(InboundCommand::payload),"command fixture size");
    mqttCallback(const_cast<char*>(MQTT_COMMAND_TOPIC),reinterpret_cast<byte*>(body.data()),
                 static_cast<unsigned int>(body.size()));
    InboundCommand incoming{};
    require(xQueueReceive(commandQueue,&incoming,0)==pdPASS,"queued through callback");
    handleCommand(String(incoming.payload));
    WireFrame frame{};
    if (strcmp(name,"RESET_ALARM")==0 && resetRequested) return "PENDING_ENVIRONMENT_SAMPLE";
    require(xQueueReceive(responseQueue,&frame,0)==pdPASS,"response frame");
    return frame.payload;
}

void coolingAndAdc() {
    resetEngine();
    sample(31.9f,4095,2000); check("A01",systemState==SystemState::NORMAL && !actuators.fanOn,"31.9 remains NORMAL");
    sample(32,4095,4000); check("A02",systemState==SystemState::HOT && actuators.fanOn,"32 enters HOT in AUTO");
    sample(31,4095,6000); check("A03",systemState==SystemState::HOT && actuators.fanOn,"31 holds HOT");
    sample(30.01f,4095,8000); check("A04",systemState==SystemState::HOT,"30.01 holds HOT");
    sample(30,4095,10000); check("A05",systemState==SystemState::NORMAL && !actuators.fanOn,"30 exits HOT");
    sample(29.99f,4095,12000); check("A06",systemState==SystemState::NORMAL,"29.99 stays NORMAL");
    sample(31.99f,4095,14000); check("A07",systemState==SystemState::NORMAL,"rising below 32 does not chatter");
    require(command("manual-mode","SET_MANUAL_MODE").find("APPLIED")!=std::string::npos,"mode receipt");
    sample(32,4095,16000); check("A08",systemState==SystemState::HOT && !actuators.fanOn,"MANUAL HOT respects fan request");
    require(command("manual-fan","FAN_ON").find("APPLIED")!=std::string::npos,"manual fan output");
    sample(32,1999,18000); check("A09",systemState==SystemState::WARNING && !actuators.fanOn,"WARNING overrides cooling");

    resetEngine();
    sample(25,2000,2000); check("B01",!sensors.gasDetected,"ADC 2000 does not switch gas on");
    sample(25,1999,4000); check("B02",sensors.gasDetected,"ADC 1999 switches gas on");
    sample(25,2600,6000); check("B03",sensors.gasDetected,"ADC 2600 retains gas flag");
    sample(25,2601,8000); check("B04",!sensors.gasDetected,"ADC 2601 switches gas off");
    sample(25,1301,10000); check("B05",!sensors.smokeCritical && sensors.gasDetected,"ADC 1301 is warning");
    sample(25,1300,12000); check("B06",sensors.smokeCritical,"ADC 1300 is critical");
    sample(25,1299,14000); check("B07",sensors.smokeCritical,"ADC 1299 is critical");
    sensors.dhtOk=temperatureRateValid=true;
    sensors.temperatureRate=TEMP_RATE_HIGH-0.001f;
    check("B08",!isHighRiskCondition(),"just below rate threshold");
    sensors.temperatureRate=TEMP_RATE_HIGH;
    check("B09",isHighRiskCondition(),"rate at threshold");
    fake::now=16000; evaluateStateMachine();
    fake::now=20999; evaluateStateMachine();
    check("B10",systemState==SystemState::HIGH_RISK,"risk holds at 4999 ms");
    fake::now=21000; evaluateStateMachine();
    check("B11",systemState==SystemState::FIRE && highRiskStartedAt==0,"risk confirms at 5000 ms");

    resetEngine();
    sensors.flameDetected=true;
    updateFlameConfirmation(2000);
    updateFlameConfirmation(2999);
    check("B12",!sensors.flameConfirmed,"flame confirmation excludes 999 ms");
    updateFlameConfirmation(3000);
    check("B13",sensors.flameConfirmed,"flame confirmation includes 1000 ms");
    sensors.flameDetected=false; updateFlameConfirmation(4000);
    fake::now=6999; check("B14",!isEnvironmentSafeAfterFire(),"clear excludes 2999 ms");
    fake::now=7000; check("B15",isEnvironmentSafeAfterFire(),"clear includes 3000 ms");

    resetEngine();
    setState(SystemState::FIRE); applyActuators();
    fake::now=30000; applyActuators();
    check("B16",actuators.pumpOn,"continuous runtime 29999 ms is permitted");
    fake::now=30001; applyActuators();
    check("F02",systemState==SystemState::FIRE && !actuators.pumpOn && pumpLimitReason &&
          std::strcmp(pumpLimitReason,"PUMP_MAX_RUNTIME")==0,"cutoff at 30000 retains FIRE and emits a reason");
    AlarmEvent event{};
    check("F02-event",xQueueReceive(eventQueue,&event,0)==pdPASS &&
          strcmp(event.type,"PUMP_RUNTIME_LIMIT")==0 && !event.pumpOn && event.pumpLimited,"cutoff observation reflects output");
}

void stateMatrix() {
    resetEngine();
    check("C-BOOT",systemState==SystemState::NORMAL && systemMode==SystemMode::AUTO && !actuators.pumpOn,"boot default");
    const SystemState common[] = {SystemState::NORMAL,SystemState::HOT,SystemState::WARNING,SystemState::HIGH_RISK};
    for (auto current : common) {
        const SystemState targets[] = {SystemState::FIRE,SystemState::HIGH_RISK,SystemState::WARNING,SystemState::HOT,SystemState::NORMAL};
        for (int input=0; input<5; ++input) {
            resetEngine();
            systemState=current;
            fake::now=2000;
            sensors.dhtOk=temperatureRateValid=true;
            sensors.flameConfirmed=input==0;
            sensors.gasDetected=input<=2;
            sensors.smokeCritical=input<=1;
            sensors.temperatureRate=input<=1 ? 1.f : 0.f;
            sensors.temperature=input==3 ? (current==SystemState::HOT ? 31.f : 32.f) : 28.f;
            evaluateStateMachine();
            std::string test=std::string("C-")+stateToString(current)+"-"+stateToString(targets[input]);
            check(test.c_str(),systemState==targets[input],"ordered branch with simultaneous candidate inputs");
        }
    }
    struct LatchedCase { SystemState from,to; bool raw, confirmed, reset; unsigned clock, clear; };
    const LatchedCase cases[]={
        {SystemState::FIRE,SystemState::SUPPRESSING,true,false,false,2000,0},
        {SystemState::FIRE,SystemState::FIRE,true,false,false,1999,0},
        {SystemState::FIRE,SystemState::POST_FIRE,false,false,false,8000,4000},
        {SystemState::FIRE,SystemState::FIRE,false,false,false,6999,4000},
        {SystemState::SUPPRESSING,SystemState::SUPPRESSING,true,false,false,8000,4000},
        {SystemState::SUPPRESSING,SystemState::POST_FIRE,false,false,false,8000,4000},
        {SystemState::SUPPRESSING,SystemState::SUPPRESSING,false,false,false,6999,4000},
        {SystemState::POST_FIRE,SystemState::FIRE,true,true,true,8000,4000},
        {SystemState::POST_FIRE,SystemState::NORMAL,false,false,true,8000,4000},
        {SystemState::POST_FIRE,SystemState::POST_FIRE,false,false,false,8000,4000},
    };
    for (int i=0;i<10;++i) {
        resetEngine();
        const auto& input=cases[i];
        systemState=input.from; stateEnteredAt=1000;
        sensors.flameDetected=input.raw; sensors.flameConfirmed=input.confirmed;
        hasDhtSample=sensors.dhtOk=true;
        fake::now=lastDhtSampleAt=input.clock;
        flameClearStartedAt=input.clear; resetRequested=input.reset;
        evaluateStateMachine();
        const std::string test="C-INCIDENT-"+std::to_string(i+1);
        check(test.c_str(),systemState==input.to,"incident hold, clear, reset or re-entry");
    }
    // C-BOOT, 20 ordinary cases, 10 incident cases and B11 cover 32 current conditions.
}

void pumpCommandsAndReset() {
    resetEngine();
    require(command("1","PUMP_ON").find("APPLIED")!=std::string::npos,"manual pump applies");
    fake::now=2000; sensors.flameDetected=sensors.flameConfirmed=true;
    evaluateStateMachine(); applyActuators();
    fake::now=3000; evaluateStateMachine(); applyActuators();
    check("F01",systemState==SystemState::SUPPRESSING && pumpStartedAt==1 && pumpClockRunning,"continuous timestamp crosses FIRE and SUPPRESSING");
    fake::now=30001; applyActuators();
    check("F01-cutoff",!actuators.pumpOn && pumpSafetyLatchedOff,"continuous manual-to-fire runtime still capped");
    check("F10-suppressing",!manualPumpRequest && !manualFanRequest,"manual requests invalidated at incident");
    check("F09-fire",command("2","PUMP_OFF").find("REJECTED")!=std::string::npos,"command lock at actual incident state");
    check("F14-lock",command("3","BUZZER_OFF").find("REJECTED")!=std::string::npos && actuators.buzzerOn,"buzzer cannot be turned off in suppression");

    resetEngine(); command("a","PUMP_ON"); fake::now=1000; command("b","PUMP_OFF");
    fake::now=1200; command("c","PUMP_ON");
    check("F01-cycle",pumpStartedAt==1200 && actuators.pumpOn,"restart after a real OFF records a new timestamp");

    resetEngine(); systemMode=SystemMode::MANUAL; setState(SystemState::WARNING); fake::now=600;
    command("d","BUZZER_OFF");
    bool phase=actuators.redLedOn;
    fake::now=1200; applyActuators();
    check("F14",!actuators.buzzerOn && actuators.redLedOn!=phase,"warning LED phase advances with buzzer overridden");

    resetEngine(); systemMode=SystemMode::MANUAL; setState(SystemState::POST_FIRE);
    fake::now=8000; flameClearStartedAt=2000; sensors.gasDetected=true; hasDhtSample=true; lastDhtSampleAt=8000;
    check("F11-gas",command("e","RESET_ALARM").find("REJECTED")!=std::string::npos,"active gas blocks reset");
    sensors.gasDetected=false;
    check("F11-invalid",command("f","RESET_ALARM").find("REJECTED")!=std::string::npos,"invalid DHT blocks reset");
    sensors.dhtOk=true; lastDhtSampleAt=3000;
    check("F11-stale",command("g","RESET_ALARM").find("REJECTED")!=std::string::npos,"stale DHT blocks reset");
    lastDhtSampleAt=8000;
    check("F09-post-fire",command("h","FAN_ON").find("REJECTED")!=std::string::npos && !actuators.fanOn,"POST_FIRE rejects a non-effective fan request");
    check("F11-pending",command("i","RESET_ALARM")=="PENDING_ENVIRONMENT_SAMPLE" &&
          systemState==SystemState::POST_FIRE,"reset remains pending until new environmental sample");
    loop();
    WireFrame result{};
    check("F11-safe",xQueueReceive(responseQueue,&result,0)==pdPASS && std::strstr(result.payload,"APPLIED") &&
          systemState==SystemState::NORMAL,"fresh valid quiet sensors allow firmware reset");

    resetEngine(); fake::now=10000; setState(SystemState::HIGH_RISK); highRiskStartedAt=2000;
    sensors.smokeCritical=sensors.dhtOk=temperatureRateValid=true; sensors.temperatureRate=1;
    evaluateStateMachine();
    require(systemState==SystemState::FIRE && highRiskStartedAt==0,"timer cleared upon completing risk");
    sensors.smokeCritical=false; flameClearStartedAt=4000; evaluateStateMachine();
    require(systemState==SystemState::POST_FIRE,"combined case may go directly to recovery");
    hasDhtSample=true; lastDhtSampleAt=10000;
    command("j","RESET_ALARM"); loop();
    fake::now=12000; sensors.smokeCritical=true; sensors.dhtOk=temperatureRateValid=true; sensors.temperatureRate=1;
    evaluateStateMachine();
    check("F06",systemState==SystemState::HIGH_RISK && highRiskStartedAt==12000,"new incident starts its own timer after reset");
}

unsigned long pulse(unsigned long start, unsigned long end, unsigned long interruption=0) {
    resetEngine();
    unsigned long fireAt=0;
    fake::flameSampler=[=](unsigned long now) {
        return now>=start && now<end && !(interruption && now>=interruption && now<interruption+60) ? LOW : HIGH;
    };
    // Read the timed signal at the actual digitalRead point, including acquisition delays.
    for (unsigned long next=20; next<end+1500; next+=20) {
        fake::now=std::max(fake::now,next);
        loop();
        if (!fireAt && systemState==SystemState::FIRE) fireAt=fake::now;
    }
    return fireAt;
}

void ioCommandsAndObservability() {
    resetEngine();
    fake::mqDigital=LOW; sample(25,4095,2000);
    check("R003",sensors.mq2Digital==LOW && systemState==SystemState::NORMAL,"MQ2 digital is observable without driving state");
    check("R026-off",fake::outputs[QUAT]==LOW && fake::outputs[BOM]==LOW && fake::outputs[BUZZER_PIN]==LOW,"GPIO OFF uses active-high polarity");
    sample(32,4095,4000);
    check("R026-on",fake::outputs[QUAT]==HIGH && fake::outputs[LED_GREEN]==actuators.greenLedOn,
          "fan and green GPIO follow HOT AUTO");
    setState(SystemState::HIGH_RISK); applyActuators();
    check("R032",fake::outputs[QUAT]==LOW && fake::outputs[BOM]==LOW &&
          fake::outputs[BUZZER_PIN]==HIGH && fake::outputs[LED_RED]==HIGH,"HIGH_RISK output matrix");
    setState(SystemState::FIRE); applyActuators();
    check("R033",fake::outputs[BOM]==HIGH && fake::outputs[LED_GREEN]==LOW,"FIRE bơm HIGH with latch open");
    setState(SystemState::POST_FIRE); applyActuators();
    check("R034",fake::outputs[BOM]==LOW && fake::outputs[QUAT]==LOW && fake::outputs[LED_RED]==HIGH,"POST_FIRE output matrix");
    unsigned displayCount=fake::oledFrames, textCount=fake::serialCalls;
    showOLED(); showSerial();
    check("R036",fake::oledFrames==displayCount+1 && fake::serialCalls>textCount,"OLED and Serial run with fake peripheral");
    oledOk=false; showOLED();
    check("R036-missing",fake::oledFrames==displayCount+1,"OLED init guard suppresses writes");
    oledOk=true;

    resetEngine(); const std::string raw="{}";
    mqttCallback(const_cast<char*>("wrong/topic"),reinterpret_cast<byte*>(const_cast<char*>(raw.data())),2);
    check("R037-topic",uxQueueMessagesWaiting(commandQueue)==0,"wrong topic does not enqueue");
    handleCommand(String("{"));
    WireFrame negative{};
    check("R037-json",xQueueReceive(responseQueue,&negative,0)==pdPASS &&
          std::strstr(negative.payload,"INVALID_JSON"),"malformed JSON rejects");
    require(command("mode-1","SET_MANUAL_MODE").find("APPLIED")!=std::string::npos,"manual mode accepted");
    require(command("fan-1","FAN_ON").find("APPLIED")!=std::string::npos,"fan request accepted");
    require(command("pump-1","PUMP_ON").find("APPLIED")!=std::string::npos,"pump request accepted");
    require(command("buzzer-1","BUZZER_ON").find("APPLIED")!=std::string::npos,"buzzer request accepted");
    check("R038",command("mode-2","SET_AUTO_MODE").find("APPLIED")!=std::string::npos &&
          systemMode==SystemMode::AUTO && !manualFanRequest && !manualPumpRequest && !manualBuzzerOverride,
          "AUTO revokes active manual requests");
    check("R037-retry",command("pump-1","PUMP_ON").find("APPLIED")!=std::string::npos && !actuators.pumpOn,
          "duplicate ID replays result without applying request again");
    handleCommand(String(R"({"commandId":"epoch","command":"FAN_ON","bootId":"previous-boot"})"));
    check("F16-boot",xQueueReceive(responseQueue,&negative,0)==pdPASS &&
          std::strstr(negative.payload,"COMMAND_EXPIRED") && !actuators.fanOn,"command for an old boot is rejected");

    resetEngine(); setState(SystemState::POST_FIRE); fake::now=10000;
    sensors.dhtOk=hasDhtSample=true; lastDhtSampleAt=10000; flameClearStartedAt=2000;
    require(command("reset-race","RESET_ALARM")=="PENDING_ENVIRONMENT_SAMPLE","reset queues from valid snapshot");
    fake::adc=1700; loop();
    check("F11-race",systemState==SystemState::POST_FIRE && !resetRequested &&
          xQueueReceive(responseQueue,&negative,0)==pdPASS &&
          std::strstr(negative.payload,"ENVIRONMENT_NOT_SAFE"),"gas on next sample cancels pending reset");
}

void timingAndTransport() {
    check("F03-short",pulse(320,1000)==0,"short signal stays below confirmation");
    check("F03-gap",pulse(300,1500,900)==0,"a sampled break restarts confirmation");
    for (unsigned long phase : {120UL,377UL,946UL,1834UL,2035UL}) {
        const auto fireAt=pulse(phase,phase+1240);
        std::cout << "MEASURE flame phase=" << phase << " confirmationMs=" << (fireAt ? fireAt-phase : 0) << '\n';
        check("F03-phase",fireAt>=phase+1000 && fireAt<=phase+1080,"stable phase reaches firmware confirmation");
    }
    resetEngine(); fake::connected=false; fake::wifi=WL_CONNECTED; fake::connectDelay=8000;
    fake::now=10000; loop();
    check("F04-local",fake::now<10100 && lastDhtSampleAt==10000,"local loop has no Wi-Fi/TLS/MQTT connect dependency");
    const auto before=fake::now;
    serviceNetwork();
    check("F04-network",fake::now-before==8000,"same connection fault confined to network service");
    fake::now=20000; loop();
    check("F04-recovery",lastDhtSampleAt==20000,"local scheduler executes after fault");
    const char* phases[]={"DNS","TCP","TLS","MQTT"};
    for (int i=0;i<4;++i) {
        resetEngine();
        fake::connected=false;
        fake::now=30000+i*15000;
        const auto started=fake::now;
        std::mutex mutex;
        std::condition_variable blocked;
        bool entered=false, released=false;
        fake::connectHook=[&] {
            std::unique_lock<std::mutex> lock(mutex);
            entered=true;
            blocked.notify_one();
            blocked.wait(lock,[&]{ return released; });
        };
        std::thread network(serviceNetwork);
        {
            std::unique_lock<std::mutex> lock(mutex);
            if (!blocked.wait_for(lock,std::chrono::seconds(1),[&]{ return entered; })) {
                released=true;
                lock.unlock();
                blocked.notify_one();
                network.join();
                throw std::runtime_error("mock network did not enter blocking stage");
            }
        }
        for (unsigned long t=started;t<=started+8000;t+=20) {
            fake::now=std::max(fake::now,t);
            fake::flame=t>=started+500 ? LOW : HIGH;
            loop();
        }
        const bool advanced=lastDhtSampleAt>=started+6000 && systemState==SystemState::SUPPRESSING;
        {
            std::lock_guard<std::mutex> lock(mutex);
            released=true;
        }
        blocked.notify_one();
        network.join();
        check((std::string("F04-")+phases[i]).c_str(),advanced,"flame and environmental ticks progress while simulated I/O waits 8000 ms");
    }

    resetEngine();
    fake::connected=false; fake::now=1000; setState(SystemState::FIRE); applyActuators();
    publishEvent("FIRE_DETECTED","CRITICAL","fixture");
    setState(SystemState::POST_FIRE);
    publishEvent("FIRE_CLEARED","INFO","fixture");
    check("F05-offline",uxQueueMessagesWaiting(eventQueue)==2,"queues incident and recovery while disconnected");
    fake::now=8000; fake::connected=true; fake::publishSucceeds=false;
    serviceEventDelivery();
    check("F05-send-fail",fake::messages.empty() && uxQueueMessagesWaiting(eventQueue)==2,"publish failure keeps both events");
    fake::now=10000; fake::publishSucceeds=true;
    serviceEventDelivery();
    JsonDocument first;
    require(!deserializeJson(first,fake::messages.back().body),"event json");
    const std::string id=first["sourceEventId"].as<std::string>();
    check("F05-replay",first["historical"]==true && !id.empty() && !fake::messages.back().retained,"event replays as non-retained historical");
    fake::now+=EVENT_RETRY_MS;
    serviceEventDelivery();
    JsonDocument retry;
    require(!deserializeJson(retry,fake::messages.back().body),"retry json");
    check("F05-retry",retry["sourceEventId"].as<std::string>()==id && uxQueueMessagesWaiting(eventQueue)==2,"same event ID survives retry");
    auto ack=id;
    mqttCallback(const_cast<char*>(MQTT_EVENT_ACK_TOPIC),reinterpret_cast<byte*>(ack.data()),static_cast<unsigned>(ack.size()));
    serviceEventDelivery();
    check("F05-ack",uxQueueMessagesWaiting(eventQueue)==1,"matching ACK releases exactly one entry");
    for (size_t i=0;i<EVENT_QUEUE_CAPACITY;i++) publishEvent("FIXTURE","INFO","queue full");
    check("F05-capacity",uxQueueMessagesWaiting(eventQueue)==EVENT_QUEUE_CAPACITY && droppedEvents==1,"queue limit preserves existing entries and counts rejected enqueue");

    resetEngine(); fake::temperature=NAN; readSensors(); collectTelemetry();
    WireFrame frame{}; require(xQueueReceive(telemetryQueue,&frame,0)==pdPASS,"quality telemetry");
    JsonDocument data; require(!deserializeJson(data,frame.payload),"telemetry json");
    check("F12",data["dhtQuality"]=="INVALID" && data["temperatureRate"].isNull() &&
          data["temperature"].isNull() && data["humidity"].isNull(),"invalid DHT is explicit and not zero-filled");
    fake::temperature=25; readSensors();
    check("F12-recovery",sensors.dhtOk && !temperatureRateValid,"first recovered sample does not span the bad interval");
}

void replay(std::istream& input) {
    std::string previous="NORMAL";
    unsigned long previousInput=0;
    for (std::string line; std::getline(input,line);) {
        if (line.empty()) continue;
        JsonDocument next;
        require(!deserializeJson(next,line),"invalid replay JSON line");
        const auto now=next["atMs"].as<unsigned long>();
        require(now>=previousInput,"replay input timestamps regress");
        previousInput=now;
        fake::now=std::max(now,fake::now);
        if (next.containsKey("temperature")) fake::temperature=next["temperature"].isNull() ? NAN : next["temperature"].as<float>();
        if (next.containsKey("humidity")) fake::humidity=next["humidity"].isNull() ? NAN : next["humidity"].as<float>();
        fake::adc=next["adc"] | fake::adc;
        fake::flame=(next["flame"] | (fake::flame==LOW)) ? LOW : HIGH;
        fake::connected=next["mqtt"] | fake::connected;
        fake::publishSucceeds=next["publishSucceeds"] | fake::publishSucceeds;
        const char* issued=next["command"] | "";
        std::string response;
        loop();
        if (*issued) response=command(next["commandId"] | "trace",issued);

        JsonDocument trace;
        trace["atMs"]=now;
        trace["processedAtMs"]=fake::now;
        trace["before"]=previous;
        trace["after"]=stateToString(systemState);
        previous=stateToString(systemState);
        trace["mode"]=modeToString(systemMode);
        trace["sensors"]["adc"]=sensors.mq2Analog;
        if (sensors.dhtOk) {
            trace["sensors"]["temperature"]=sensors.temperature;
            trace["sensors"]["humidity"]=sensors.humidity;
        }
        trace["sensors"]["dhtOk"]=sensors.dhtOk;
        if (temperatureRateValid) trace["sensors"]["temperatureRate"]=sensors.temperatureRate;
        trace["guards"]["gas"]=sensors.gasDetected;
        trace["guards"]["criticalSmoke"]=sensors.smokeCritical;
        trace["guards"]["flameRaw"]=sensors.flameDetected;
        trace["guards"]["flameConfirmed"]=sensors.flameConfirmed;
        trace["guards"]["highRisk"]=isHighRiskCondition();
        trace["guards"]["canReset"]=canResetAfterFire();
        trace["timers"]["stateEnteredAt"]=stateEnteredAt;
        trace["timers"]["pumpStartedAt"]=pumpStartedAt;
        trace["timers"]["flameFirstDetectedAt"]=flameFirstDetectedAt;
        trace["timers"]["flameClearStartedAt"]=flameClearStartedAt;
        trace["timers"]["highRiskStartedAt"]=highRiskStartedAt;
        trace["outputs"]["fan"]=actuators.fanOn;
        trace["outputs"]["pump"]=actuators.pumpOn;
        trace["outputs"]["pumpLimited"]=pumpSafetyLatchedOff;
        trace["outputs"]["buzzer"]=actuators.buzzerOn;
        trace["outputs"]["red"]=actuators.redLedOn;
        trace["outputs"]["green"]=actuators.greenLedOn;
        if (response=="PENDING_ENVIRONMENT_SAMPLE") trace["commandPending"]=true;
        else if (!response.empty()) trace["commandResponse"]=serialized(response);
        trace["eventQueueSize"]=uxQueueMessagesWaiting(eventQueue);
        auto messages=trace["mqtt"].to<JsonArray>();
        serviceNetwork();
        for (const auto& published : fake::messages) {
            auto node=messages.add<JsonObject>();
            node["topic"]=published.topic;
            node["payload"]=serialized(published.body);
        }
        fake::messages.clear();
        serializeJson(trace,std::cout);
        std::cout << '\n';
    }
}
}

int main(int argc,char**) {
    setup();
    try {
        if (argc>1) {
            replay(std::cin);
        } else {
            coolingAndAdc();
            stateMatrix();
            pumpCommandsAndReset();
            ioCommandsAndObservability();
            timingAndTransport();
            std::cout << "Checks passed: " << passed << '\n';
        }
    } catch (const std::exception& error) {
        std::cerr << "FAIL " << error.what() << '\n';
        return 1;
    }
}
