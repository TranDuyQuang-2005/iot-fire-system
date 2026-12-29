# FIRMWARE FLASH VERIFY REPORT

## Phát hành An Tâm 1.3.1

Chủ dự án xác nhận bằng văn bản bơm, quạt và còi đã cách ly độc lập và giám sát tại chỗ.

COM7 FLASH_VERIFIED. Sao lưu đủ 4194304 byte bằng Windows DPAPI, đối chiếu SHA-256 1acec547269d1627c2c283ea21aaeeec56dc28e24987208c4c598adedf1fcd31. Đối chiếu app0 địa chỉ 0x10000 với SHA-256 của bản phát hành. Dữ liệu phân vùng sau ghi {"nvs":true,"otadata":true,"partition_table":true}. Lượt af01c21 đối chiếu NVS, otadata và bảng phân vùng trong cùng phiên ROM.

Phương án rollback sử dụng sao lưu của chính COM7 dưới cùng tài khoản Windows, kiểm hash và bộ chọn OTA. Trong cửa sổ cách ly đã xác nhận, ưu tiên khôi phục đúng app0 cũ. Bảo toàn NVS, otadata và bảng phân vùng. Sau rollback đối chiếu MQTT, telemetry và trạng thái tải trước khi kết thúc bảo trì.
