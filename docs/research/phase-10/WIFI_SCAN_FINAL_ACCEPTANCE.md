# WIFI SCAN FINAL ACCEPTANCE

## Phát hành An Tâm 1.3.1

Phase 10 ghi 0/3 online, 0/1 Android offline trước ứng viên. COM7 của build 22f0d54 ghi start -1 và completion -2 sau 2.412 ms ở AP+STA, đúng ngưỡng nội bộ 120 × 20 ms của Arduino core. GATT chuyển yêu cầu và trạng thái, nên lỗi quan sát được xảy ra ở khâu chờ scan. Commit af01c21 chờ sự kiện scan hoàn tất từ SDK và có hạn an toàn cho sự kiện bị mất. [Espressif Wi-Fi driver](https://docs.espressif.com/projects/esp-idf/en/v4.4/esp32/api-guides/wifi.html)

 Candidate hiện tại có kết quả host PASS và ba mốc scan start, completion, serialization. Android hiện phân biệt lỗi quét, không có mạng và kết quả.

Lượt đã nghiệm thu trên thiết bị 22f0d54: online 0/3; lượt chẩn đoán trả -2 sau 2.412 ms. af01c21: online 3/3 và Android offline 3/3. Log COM7 online ghi 3.399, 3.402 và 3.399 ms, mỗi lượt lọc 12 mạng và sự kiện SDK status 0.. Mục tiêu 3 lượt online và 3 lượt offline, kèm mã lượt và kết quả người dùng nhìn thấy. Hồi quy host xác nhận ngưỡng Arduino 2.412 ms không làm kết thúc scan trước sự kiện SDK.
