# Phase 0B · Changelog rule

Baseline `fa07a40d516af7780dfe508dd37741216409b049`, QA checkpoint `0e1c9ee29752017dcdf23a65ccde9214065a8b62`, commit code `f8b2e05cd838023571e3a330ac94cad01d14cf5c`.

Cập nhật **70** rule gốc và thêm **4** rule giao thức, khử trùng hoặc đối soát. ID cũ được giữ. Các nguồn gốc ghi riêng trong CSV, nguồn Phase 0B theo commit code tại các hàng đã sửa. Tùy chọn Worker realtime hiện diện từ QA checkpoint.

| Phạm vi | Rule |
| --- | --- |
| F03/F04/F16 | R001 |
| F03 | R002, R009, R010, R011, R015, R019 |
| F11/F12 | R007 |
| F12 | R008, R012, R115 |
| F11 | R013, R018, R046 |
| F03/F11 | R017 |
| F06 | R020 |
| Cooling | R022 |
| F01/F06/F10 | R024 |
| F04 | R025, R036 |
| F01 | R027 |
| F01/F02 | R028 |
| F14 | R031 |
| F09/F11 | R034 |
| F09/F16 | R037, R083 |
| F09/F10 | R040, R044 |
| F02/F09 | R042 |
| F09/F14 | R045 |
| F09/F13/F16 | R047, R105 |
| F04/F10 | R048 |
| F04/F05 | R049, R054 |
| F03/F04 | R050 |
| F05 | R051, R071, R092, R116, R133, R136 |
| F02/F15 | R052, R122 |
| F02/F12/F16 | R053 |
| F04/F13 | R059 |
| F08/F12/F16 | R061, R062 |
| F02/F12 | R066, R112, R132 |
| F08 | R068 |
| F02/F05 | R072 |
| F02/F05/F15 | R074 |
| F15 | R077 |
| F08/F16 | R080, R093 |
| F08/F09 | R081, R103 |
| F13/F16 | R082, R084, R104, R135 |
| F05/F12 | R086, R111 |
| F07/F12/F16 | R091 |
| F16 | R094, R095, R134 |
| F05/F15 | R100 |
| F13 | R108, R119 |
| F02/F09/F13 | R118 |
| F09/F13 | R120 |

Chỉ đổi giá trị làm mát 40/37→32/30 °C. Ngưỡng phát hiện cháy giữ nguyên. Tick mới và timer transport/quality phục vụ reliability. HOT không tạo FIRE push. Giữ bảy state, **32 điều kiện khả thi** gồm 22 đổi, 9 giữ, 1 boot. Cạnh NORMAL→FIRE theo timer HIGH_RISK cũ bị loại. Reset được đánh giá lại tại mẫu môi trường mới.

Giao diện thay nhãn output/quality và vòng đời lệnh trong cấu trúc hiện tại. Không sửa CSS, assets, pet, theme hoặc bố cục. Migration có phiên bản và chỉ chạy PostgreSQL test. Authority vẫn ở firmware.
