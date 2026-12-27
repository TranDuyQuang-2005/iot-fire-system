#pragma once
#include <cstring>
#include <cstdint>
#include <map>
#include <string>
#include <vector>

namespace fake {
inline std::map<std::string,std::vector<uint8_t>> nvs;
inline bool nvsWritable=true;
inline size_t nvsWrites=0;
}
class Preferences {
public:
    bool begin(const char*,bool) { return true; }
    bool isKey(const char* key) { return fake::nvs.count(key)!=0; }
    size_t getBytes(const char* key,void* dst,size_t size) {
        auto it=fake::nvs.find(key);
        if(it==fake::nvs.end() || it->second.size()!=size) return 0;
        std::memcpy(dst,it->second.data(),size);
        return size;
    }
    size_t putBytes(const char* key,const void* src,size_t size) {
        if(!fake::nvsWritable) return 0;
        const auto* bytes=static_cast<const uint8_t*>(src);
        fake::nvs[key]={bytes,bytes+size};
        ++fake::nvsWrites;
        return size;
    }
    uint8_t getUChar(const char* key,uint8_t fallback=0) {
        uint8_t v; return getBytes(key,&v,sizeof(v))?v:fallback;
    }
    uint32_t getUInt(const char* key,uint32_t fallback=0) {
        uint32_t v; return getBytes(key,&v,sizeof(v))?v:fallback;
    }
    size_t putUInt(const char* key,uint32_t v) { return putBytes(key,&v,sizeof(v)); }
    size_t putUChar(const char* key,uint8_t v) { return putBytes(key,&v,sizeof(v)); }
    bool remove(const char* key) {
        if(!fake::nvsWritable || !fake::nvs.erase(key)) return false;
        ++fake::nvsWrites;
        return true;
    }
};
