# Phase 1B · Staging và checkpoint phần cứng

Nhánh `feature/an-tam-phase-1b-staging` xuất phát từ `8767703d661204d29c0f272a0bd2026ba85ba147`, kế thừa Phase 0B, 0C và 1A. Tám lượt thực nghiệm mô phỏng qua MQTT Aedes, ASP.NET, PostgreSQL và SignalR đạt ở 1/5/20/100 thiết bị. Hai lượt mỗi quy mô. Angular kiểm thêm luồng đăng nhập, tenant, chọn nhà/phòng, telemetry trực tiếp và timeline.

Đã kiểm 1512 giao nhận telemetry theo kịch bản tải, 252 event unique, tám duplicate chủ động ngăn ghi trùng. Không có event mất ngoài dự kiến hoặc dispatch chéo tenant trong lượt đo. Scope thử là localhost; có kết quả restart broker, PostgreSQL/backend, legacy, watermark và command response lỗi/timeout.

Chưa có ESP32/Android thật, chứng cứ hybrid vật lý, FCM staging hoặc quyết định retention. V3 giữ nguyên. Hồ sơ kèm manifest thu thập thụ động và checklist để chuyển sang bàn thử.
