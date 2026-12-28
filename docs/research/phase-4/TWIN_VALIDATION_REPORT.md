# Mở rộng firmware-based Twin

Năm kịch bản mới chạy bằng host C++ tại baseline firmware. 81 frame lặp lại cùng checksum trace. Cả tám dòng chuyển còn chưa quan sát trong ma trận Phase 3 đã được kích hoạt ở mức harness, gồm T004, T009, T018, T019, T021, T022, T026 và T031. Hai guard cùng cạnh HIGH_RISK → FIRE được phân biệt bằng flameConfirmed và risk timer. Phase 4 quan sát 14 ID chuyển tổng cộng trên các fixture mới, trong đó có T034 khi mô phỏng phục hồi reboot.

Ca phối hợp dùng DHT không cập nhật, mất mạng, lỗi publish/NVS giả lập, điều kiện gas và flame sát biên, và mô phỏng reboot. Firmware log ghi pump off khi khôi phục fence trong ca reboot. Thử các lựa chọn tư vấn NONE, REVIEW, UNAVAILABLE trên mỗi frame, thu **243/243** đối chiếu cùng state/fan/pump/buzzer. Điều này kiểm tra tách đường tư vấn trong code nghiên cứu. Chưa có coverage mức từng dòng của 141 rule, parity vật lý mới hoặc số đo GPIO/NVS.

Bảng kết quả chỉ đếm guard mà timeline cùng C++ có thể phân biệt theo catalog. Các hold/boot dùng quy ước ghi nhận của host. [Ma trận](TWIN_COVERAGE_UPDATE.csv) · [Kịch bản](INTEGRATED_FAULT_SCENARIOS.csv).
