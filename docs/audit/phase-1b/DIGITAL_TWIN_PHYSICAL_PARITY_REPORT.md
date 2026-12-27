# Digital Twin · Đối chiếu với thiết bị thật

Phase 1A đối chiếu bốn mốc host/Twin trùng state, output và timestamp logic. Phase 1B dùng trace Twin qua transport thật trong loopback và có kết quả thử lệnh lên host firmware. Không có trace hardware để ghép thời gian.

Khi có phép đo, ghép fixture theo build hash, scenario, input ADC/Flame/DHT, boot ID, local sample clock và timeline. Báo state agreement theo đoạn, event/transition agreement, output logic theo cặp, GPIO/relay theo lớp và time deviation p50/p95/max. Ghi rule và bước chưa bao phủ rõ. Giữ jitter riêng khi Wi-Fi nhàn hoặc tải. Parity thực tế UNVERIFIED.
