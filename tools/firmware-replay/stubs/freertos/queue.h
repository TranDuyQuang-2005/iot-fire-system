#pragma once
#include "FreeRTOS.h"
#include <cstring>
#include <deque>
#include <mutex>
#include <vector>
struct FakeQueue {
    std::mutex lock;
    size_t limit, bytes;
    std::deque<std::vector<char>> frames;
    FakeQueue(size_t limit, size_t bytes) : limit(limit), bytes(bytes) {}
};
using QueueHandle_t = FakeQueue*;
inline QueueHandle_t xQueueCreate(size_t limit,size_t bytes) { return new FakeQueue(limit,bytes); }
inline BaseType_t xQueueSend(QueueHandle_t queue,const void* data,int) {
    std::lock_guard<std::mutex> guard(queue->lock);
    if (queue->frames.size() == queue->limit) return pdFAIL;
    const auto* first = static_cast<const char*>(data);
    queue->frames.emplace_back(first,first+queue->bytes);
    return pdPASS;
}
inline BaseType_t xQueueOverwrite(QueueHandle_t queue,const void* data) {
    std::lock_guard<std::mutex> guard(queue->lock);
    const auto* first = static_cast<const char*>(data);
    queue->frames.clear();
    queue->frames.emplace_back(first,first+queue->bytes);
    return pdPASS;
}
inline BaseType_t xQueueGet(QueueHandle_t queue,void* data,bool pop) {
    std::lock_guard<std::mutex> guard(queue->lock);
    if (queue->frames.empty()) return pdFAIL;
    std::memcpy(data,queue->frames.front().data(),queue->bytes);
    if (pop) queue->frames.pop_front();
    return pdPASS;
}
inline BaseType_t xQueuePeek(QueueHandle_t queue,void* data,int) { return xQueueGet(queue,data,false); }
inline BaseType_t xQueueReceive(QueueHandle_t queue,void* data,int) { return xQueueGet(queue,data,true); }
inline size_t uxQueueMessagesWaiting(QueueHandle_t queue) {
    std::lock_guard<std::mutex> guard(queue->lock);
    return queue->frames.size();
}
