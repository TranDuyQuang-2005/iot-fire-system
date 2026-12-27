# Parity Arduino IDE và PlatformIO

So sánh cặp `firmware/src/main.cpp` và sketch Arduino, `config.h`, `types.h` và `durable_store.h` theo nội dung. Từng cặp dùng cùng rule local và actuator khi cấu hình thử tương đương. Firmware giữ NORMAL, HOT, WARNING, HIGH_RISK, FIRE, SUPPRESSING và POST_FIRE, 32→HOT, thoát HOT tại 30°C, ngưỡng cháy theo Phase 0B.

Host shared C++ kiểm tra journal, cutoff, recovery boot và RESET. Cùng nguồn phần điều khiển biên dịch thành công với hai target. Điều này không đo sai lệch driver hoặc thời gian FreeRTOS giữa core 2.0.17 và 3.3.12. Các khác biệt vật lý cần kiểm tra bằng đồng hồ và log trên cùng ESP32.
