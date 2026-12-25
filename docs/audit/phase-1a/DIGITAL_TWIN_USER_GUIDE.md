# Chạy Digital Twin

Chạy tại gốc worktree. Cần Python 3.10+, MSVC/Windows SDK và ArduinoJson `src` phiên bản 7.4.3. Thay phần trong dấu ngoặc nhọn bằng đường dẫn thực tế.

```powershell
tools/firmware-replay/run.ps1 -ArduinoJsonSrc <ArduinoJson-src> -OutputDir <work> -HostSource twin_host.cpp -CompileOnly
python -B tools/digital-twin/twin.py --host <work>/twin_host.exe --device SIM-demo --scenario trace.ndjson --output timeline.json
python -B tools/digital-twin/verify.py --host <work>/twin_host.exe --out <work>/verify
python -B tools/digital-twin/multi_device.py --host <work>/twin_host.exe --out <work>/scale
```

Kịch bản nhận JSON `{"untilMs":8000,"steps":[{"atMs":0,"temperature":25,"humidity":65,"adc":3000},{"atMs":2250,"temperature":32}]}` hoặc NDJSON mỗi dòng một step. Mốc ms không giảm, tối đa 10 phút mỗi lần. Replay Phase 0B đọc `steps`, `input` hoặc NDJSON input. Mặc định ACK event trong host; đặt `ackEvents:false` để xem journal phụ thuộc reconnect/reboot.

Input gồm `temperature`, `humidity`, `adc`, `flame`, `wifi`, `publishSucceeds`, `storageFault`, `reboot`, `powerLoss`, `command`, `commandId`, `ttlSeconds`, `verifiedOnSite`, `pauseEnvironmentalSampling` và `stuck`. DHT lỗi dùng `null`. Dùng `{"stuck":{"temperature":31}}` rồi `{"stuck":{"temperature":"RELEASE"}}` để giữ và giải phóng input. Bật `pauseEnvironmentalSampling` để tạo mẫu cũ trong khi flame tick chạy, tắt để lấy mẫu lại.

Bỏ `--scenario` để vào shell. `set <JSON>` thêm input tại giờ hiện tại, `step <ms>` tăng giờ, `run` phát timeline, `pause` hoặc `resume` chặn hoặc cho phép lần chạy tiếp theo, `reset` xóa kịch bản, `speed <x>` chỉnh tốc độ hiển thị, `export <path>` xuất dữ liệu. Export nhận JSON, NDJSON hoặc CSV theo đuôi. Pause hoạt động giữa các lần chạy.
