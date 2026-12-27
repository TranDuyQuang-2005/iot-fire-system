# Phương pháp Firmware-based Digital Twin

Công cụ dùng host C++ cho máy trạng thái của firmware hiện hành và adapter `tools/twin` để replay, dùng clock ảo xác định và giả lập I/O. Fixture mới nhắm vào biên nhiệt thấp, ưu tiên gas, flame khi HOT/WARNING, DHT không hợp lệ, hết risk và reboot trong mất mạng. Kiểm tra đối chứng từng frame về trạng thái, ngõ ra, timer và thứ tự. Trace được xuất JSON, băm SHA-256 và chạy lặp. Trace dùng timestamp ảo và dữ liệu SIMULATED.

Ba mức kiểm chứng:

1. Host-to-Twin so cùng bản C++ qua hai đường xử lý cho đầu vào ghép được.
2. Simulation-to-reference kiểm tra mệnh đề fixture và chuyển trạng thái đã ghi trên timeline. Yêu cầu phase/cutoff và RESET đã được benchmark trong harness kế thừa.
3. Twin-to-ESP32 kế thừa 42/42 cửa sổ ghép được trong 44 frame production, chủ yếu NORMAL. Hai frame không ghép không góp vào tử số.
