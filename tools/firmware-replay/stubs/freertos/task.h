#pragma once
#include "FreeRTOS.h"
namespace fake { inline unsigned delayedTaskTicks = 0; }
constexpr int tskIDLE_PRIORITY=0;
inline void vTaskDelay(unsigned ticks) { fake::delayedTaskTicks+=ticks; }
inline BaseType_t xTaskCreatePinnedToCore(void(*)(void*),const char*,unsigned,void*,int,void*,int) { return pdPASS; }
