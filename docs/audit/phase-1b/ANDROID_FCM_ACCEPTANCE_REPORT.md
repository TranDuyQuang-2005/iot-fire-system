# Android và FCM

Android SDK/ADB có trên máy. Chưa có thiết bị Android được xác nhận hoặc project FCM staging được cấp. FCM tắt rõ trong runner. Bài kiểm foreground/background, cold start, resume, deep-link theo nhà/phòng, duplicate push, và Native WebView đều BLOCKED.

Chuẩn bị matrix cho bản Android thử với project Firebase staging riêng. Dùng tenant/room/ID dành riêng, theo dõi payload và kết quả deep-link ở từng trạng thái app. Ghi thiết bị, version app, tracing sourceEventId và app permission. Kịch bản Chromium mobile viewport kiểm giao diện web và không thay cho Native WebView.
