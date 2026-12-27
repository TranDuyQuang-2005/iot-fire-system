#pragma once
#include <cstddef>
using BaseType_t = int;
constexpr BaseType_t pdPASS=1, pdFAIL=0;
inline unsigned pdMS_TO_TICKS(unsigned ms) { return ms; }
