# Rollback

Worker live `a0809374-9349-47fc-bb33-a13c537dcbd7` và Firebase live `314f26d5e87299d9` đang phục vụ. Mốc rollback Worker là `63a19e40-f7c9-4ac5-a77f-7cd418c111f2`, mốc Hosting là version `1e676ba4e9b99da0`, release `1798226338448000`. Chỉ rollback dịch vụ bị ảnh hưởng sau khi xác định lỗi.

Ảnh checkpoint ESP32 4 MiB đã kiểm SHA‑256 trong DPAPI. Khi đủ điều kiện phần cứng, tạo backup mới của chính bo trước khi ghi. Xác minh bảng phân vùng và boot selector live, cùng nội dung app slot sẽ ghi. Nếu boot hoặc đọc lại lỗi, giữ trạng thái bảo trì đã xác minh và phục hồi riêng app slot từ backup mới đã kiểm. Không lấy ảnh cũ ghi toàn chip theo mặc định. Giữ bootloader, bảng partition, NVS, OTA metadata, filesystem và slot còn lại.

Backup Supabase trước hai migration đã khôi phục thử trong instance cô lập. Việc hoàn nguyên database production cần đánh giá dữ liệu sinh sau backup. APK Android dùng cùng chứng thư và versionCode tiến khi cần phát hành bản sửa.
