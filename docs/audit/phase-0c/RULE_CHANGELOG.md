# Thay đổi rule từ V2 sang V3

Baseline V3 giữ toàn bộ 136 ID đã tồn tại. 27 rule cập nhật, 109 rule giữ hành vi, 5 rule bổ sung. Không tái sử dụng ID chuyển trạng thái T003 đã bị loại ở V2. T034 bổ sung BOOT → FIRE khi fence mở. T001 và T032 làm rõ điều kiện boot/reset.

### Rule cập nhật

- `R001` Khởi tạo epoch và journal NVS ngoài local tick; GPIO khởi động OFF, sau đó có thể báo FIRE từ fence chưa đóng.
- `R018` RESET từ POST_FIRE chỉ xét với yêu cầu có xác nhận hiện trường, đúng boot, còn hạn, lấy mẫu lại và không tái cháy.
- `R024` Chuyển state/timer gồm khôi phục FIRE theo fence; không khởi tạo một chu kỳ chạy bơm mới cho cùng sự cố.
- `R027` Bắt đầu đếm runtime khi bật output sau xác nhận fence đã ghi bền vững.
- `R028` Ngắt tại tick đạt 30 giây, giữ khóa cả khi chuyển FIRE/SUPPRESSING; reboot có fence đang mở giữ output OFF.
- `R029` Điều khiển NORMAL giữ AUTO/MANUAL; bơm MANUAL đi qua fence ghi bền vững và khóa an toàn.
- `R033` FIRE/SUPPRESSING duy trì cảnh báo; kết quả output bơm phụ thuộc fence và cutoff riêng.
- `R042` PUMP_ON thuộc MANUAL và NORMAL chỉ APPLIED sau output; ghi fence lỗi hoặc khóa an toàn thì từ chối.
- `R046` RESET kiểm chứng verifiedOnSite, boot ID, thời hạn, đồng hồ, mẫu mới và điều kiện môi trường; tái cháy có ưu tiên.
- `R049` Reconnect dùng lại sự kiện đã journal với ID cũ, tách thời điểm phát và đánh dấu historical theo ngữ cảnh.
- `R051` Chuyển state tạo sự kiện vào staging, chỉ phát từ journal; có sự kiện phục hồi fence sau reboot.
- `R053` Telemetry thêm bootEpoch, outboxHealth và nguyên nhân khóa bơm; nguồn output vẫn là firmware.
- `R054` Thêm task storage, queue giao tiếp hữu hạn, phát từ head bền vững, báo áp lực và lỗi.
- `R061` Kiểm tra thông điệp theo device trên topic trước xử lý; tiếp nhận epoch và watermark theo thiết bị.
- `R062` Ưu tiên dữ liệu nguồn qua watermark bền vững trước realtime, lấy mẫu và state runtime.
- `R066` Persist telemetry theo chính sách lấy mẫu sau khi watermark chấp nhận; watermark không chờ kỳ lưu reading.
- `R071` Ghi thời điểm gửi event cùng dữ liệu nguồn và nhận; ACK khi ingest bền vững được công nhận.
- `R079` RESET cần quyền ADMIN, đích tồn tại và xác nhận hiện trường trên API.
- `R082` Command RESET lưu actor và verifiedOnSite, gửi boot và thời hạn dùng để firmware kiểm tra.
- `R093` Worker so sánh epoch và sequence trong trạng thái Durable Object; dữ liệu thiếu thứ tự bị giới hạn.
- `R100` Worker chuyển sentAtUnix vào RPC dedupe; historical giữ luồng lưu mà không nâng thành cảnh báo trực tiếp.
- `R103` Worker yêu cầu vai trò ADMIN và attestation trước RESET, gắn boot/thời hạn khi gửi.
- `R112` Giao diện hiển thị nguyên nhân PUMP_REBOOT_HOLD theo payload thực tế.
- `R118` RESET hiện hữu yêu cầu người dùng xác nhận đã kiểm tra hiện trường trước POST.
- `R133` ACK đúng topic device và đúng head ID; NVS erase thành công mới tiến head, retry nếu erase lỗi.
- `R134` Duy trì bootEpoch, sequence và thời điểm nguồn xuyên restart; legacy chỉ có thứ tự đến và bị chặn sau nguồn ordered.
- `R136` RPC nguyên tử nhận thêm thời điểm gửi mà vẫn giữ overload cũ và uniqueness của event.

### Rule bổ sung

- `R137` Khôi phục fence của bơm. Khi NVS còn armed, phục hồi FIRE, giữ bơm OFF với PUMP_REBOOT_HOLD đến khi hoàn tất RESET.
- `R138` Journal sự kiện bền vững. NVS lưu bản ghi checksum và event ID ổn định trước publish; phục hồi chưa ACK sau reboot.
- `R139` Xác nhận hiện trường khi RESET. API ghi actor/attestation từ ADMIN; firmware xác minh boot, hạn và điều kiện lấy mẫu trước khi thực thi.
- `R140` Watermark bền vững theo thiết bị. CAS DB theo device lưu loại nguồn, boot, epoch, sequence, timestamp; stale/duplicate không thay thế latest.
- `R141` Áp lực và hỏng journal. Giữ bản ghi đã commit; báo hỏng hoặc hàng đợi đầy, không tự evict; không phát từ bản ghi không kiểm chứng.

Rule giữ nguyên là mọi mục `phase_0c_status=UNCHANGED` trong `RULE_BASELINE_V3.json`. Các rule và chuyển trạng thái V2 còn truy nguyên ở `../phase-0b/RULE_BASELINE_V2.json`.
