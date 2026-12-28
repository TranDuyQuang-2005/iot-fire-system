# Trạng thái đánh giá hiệu chỉnh Small Scale

**BLOCKED.** Phase 4 đã mở Small Scale. Kết quả gốc 33/33 UNKNOWN được giữ nguyên. Phase 5 chỉ kiểm tra quy ước đồng hồ, không chạy suy luận lại và không phát hành dataset phiên bản mới khi ánh xạ thời gian còn chưa xác minh. [Hồ sơ đồng hồ](EN54_TIMEBASE_VALIDATION.md)

Sau khi có log, quy ước export hoặc xác nhận từ tác giả, lưu nguồn, SHA‑256 và công thức chuyển đổi theo phiên bản riêng. Hạn chấm cần xác định từ tập phát triển và protocol nguồn trước khi chạy lại. Kết quả sẽ mang nhãn corrected evaluation. Một cohort khác chưa mở cần dùng cho kiểm định xác nhận mới.

## Bản nháp hỏi tác giả

> Dear EN‑54 dataset maintainers,
>
> We are reproducing the Small Scale experiments in your Zenodo deposit (DOI 10.5281/zenodo.5707399). The exported column named `mSeconds` increases by one per row. The documentation describes 10 Hz acquisition and also describes one-second segments. Could you confirm what one increment of `mSeconds` represents in the released CSVs, and whether this column comes from the acquisition clock or a sample counter after export? If possible, could you provide one example with the clock values of experiment start, the first intervention or ignition, and the end of the recording?
>
> Thank you for your help documenting a reproducible time conversion.

Bản nháp chưa gửi. Chỉ gửi sau khi người dùng xác nhận.
