# Firmware host replay

Build the host executable with a C++17 toolchain and ArduinoJson 7. The include search order is `stubs`, the target firmware's source/include paths, then ArduinoJson. The executable includes the production entry point. Fake inputs, MQTT queues, GPIO and clock live under `stubs/`.

| Executable | Source | Mode |
|---|---|---|
| Host regression | `replay.cpp` | No arguments runs assertions. `--replay` consumes one JSON object per input line and emits one trace object per line |
| Baseline reproduction | `reproduce.cpp` | Compile against the audited `fa07a40` firmware sources, with these stubs. It prints each condition observed on the baseline |

Use the `run.ps1` wrapper on a Visual Studio C++ Windows host. Supply a local ArduinoJson 7 `src` directory and an output directory outside the source tree. Passing `-BaselineFirmware` selects the legacy reproduction. The test runs in-process and uses no OS sockets, board or flash.

Replay inputs are partial snapshots with monotonically increasing `atMs`, plus optional `temperature`, `humidity`, `adc`, `flame`, `mqtt`, `publishSucceeds`, `command` and `commandId`. Null temperature or humidity simulates a failing DHT reading. Advance the input at 20 ms increments for flame tests, with room for the original ADC acquisition wait. Sparse inputs exercise only the ticks explicitly passed. Fixtures in the report include sensor snapshots, predicate flags, state/mode, timers, GPIO, responses and MQTT frames.

Input clocks are controllable, and network blocking is a simulated transport contract. The host timings do not model GPIO voltages, sensor optics, DHT interrupts or the ESP32 FreeRTOS scheduler and Wi-Fi driver.
