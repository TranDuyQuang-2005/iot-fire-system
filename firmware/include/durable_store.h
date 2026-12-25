#pragma once
#include <Preferences.h>
#include <stddef.h>

constexpr size_t DURABLE_CAPACITY = 32;

struct StorageHealth {
  bool ready;
  bool pumpArmed;
  bool fault;
  bool full;
  uint32_t epoch;
  uint16_t corrupt;
  uint32_t pumpRevision;
};

// Persist only fixed-size values. No pointers, wall-clock dependencies, or writes on retries.
struct DurableAlarm {
  uint32_t version;
  uint32_t order;
  uint32_t uptime;
  uint32_t digest;
  int64_t occurred;
  uint32_t disconnected;
  char id[96];
  uint8_t kind, state, pumpOn, pumpLimited;
};

class DurableStore {
  Preferences storage;
  DurableAlarm items[DURABLE_CAPACITY]{};
  bool damaged[DURABLE_CAPACITY]{};
  size_t used = 0;
  uint32_t latest = 0;
  StorageHealth health{};
  static uint32_t checksum(DurableAlarm item) {
    item.digest = 0;
    uint32_t hash = 2166136261u;
    const auto* bytes = reinterpret_cast<const uint8_t*>(&item);
    for (size_t i = 0; i < sizeof(item); ++i) hash = (hash ^ bytes[i]) * 16777619u;
    return hash;
  }
  static void key(size_t slot, char (&buffer)[8]) { snprintf(buffer, sizeof(buffer), "ev%02lu", (unsigned long)slot); }

public:
  StorageHealth status() const { return health; }

  void open() {
    if (!storage.begin("antam-v3", false)) { health.fault = true; return; }
    const uint32_t previousEpoch = storage.getUInt("epoch", 0);
    if (previousEpoch == UINT32_MAX || storage.putUInt("epoch", previousEpoch + 1) != sizeof(uint32_t)) {
      health.fault = true;
      return;
    }
    health.epoch = previousEpoch + 1;
    const uint8_t pumpFlag = storage.getUChar("pump", storage.isKey("pump") ? 2 : 0);
    if (pumpFlag > 1) { health.fault = true; return; }
    health.pumpArmed = pumpFlag == 1;
    for (size_t i = 0; i < DURABLE_CAPACITY; ++i) {
      char name[8]; key(i, name);
      if (!storage.isKey(name)) continue;
      DurableAlarm record{};
      if (storage.getBytes(name, &record, sizeof(record)) != sizeof(record) ||
          record.version != 1 || !record.order || !record.id[0] ||
          !memchr(record.id, '\0', sizeof(record.id)) || record.digest != checksum(record)) {
        damaged[i] = true;
        ++health.corrupt;
      } else {
        items[i] = record;
        latest = record.order > latest ? record.order : latest;
      }
      ++used;
    }
    health.full = used == DURABLE_CAPACITY;
    health.ready = true;
  }

  bool armPump(bool value) {
    if (!health.ready) return false;
    if (value == health.pumpArmed) return true;
    if (storage.putUChar("pump", value ? 1 : 0) != 1) { health.fault = true; return false; }
    health.pumpArmed = value;
    return true;
  }

  bool enqueue(DurableAlarm record) {
    if (!health.ready || health.full) return false;
    if (latest == UINT32_MAX) { health.fault = true; return false; }
    for (size_t i = 0; i < DURABLE_CAPACITY; ++i) {
      if (damaged[i] || items[i].order) continue;
      char name[8]; key(i, name);
      record.version = 1;
      record.order = latest + 1;
      record.digest = checksum(record);
      if (storage.putBytes(name, &record, sizeof(record)) != sizeof(record)) { health.fault = true; return false; }
      latest = record.order;
      items[i] = record;
      health.full = ++used == DURABLE_CAPACITY;
      return true;
    }
    return false;
  }

  const DurableAlarm* head() const {
    const DurableAlarm* result = nullptr;
    for (auto& item : items)
      if (item.order && (!result || item.order < result->order)) result = &item;
    return result;
  }

  bool acknowledge(const char* id) {
    const DurableAlarm* item = head();
    if (!item || strcmp(id, item->id) != 0) return false;
    const size_t index = item - items;
    char name[8]; key(index, name);
    if (!storage.remove(name)) { health.fault = true; return false; }
    items[index] = {};
    --used;
    health.full = false;
    return true;
  }
};
