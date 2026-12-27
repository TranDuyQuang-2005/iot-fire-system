# F05 · NVS, journal và dung lượng

Phân vùng nvs đọc được ở offset 0x9000, size 20.480 B. Đây là kích thước partition, không phải free entries hay số slot journal còn trống. Phase 0C có journal 32, staging 32. Mất nguồn trước commit, write/erase p50/p95/max, queue pressure, event loss và jitter HW-06 chưa có phép đo phần cứng. Chưa thay đổi partition, capacity hoặc quota.
