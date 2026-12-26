# Multi-tenant · API, MQTT và SignalR

Home có Room và Membership; device code immutable. Staging lấy username từ JWT để resolve membership trong DB. Owner chuyển thiết bị trong cùng nhà bằng transaction và audit. Operator phát command thông thường, Viewer có quyền đọc, RESET vẫn cần ADMIN cùng quyền của nhà. Scoped GET, history, event ID, alerts/ack, command và dispatch SignalR.

Broker loopback ACL sử dụng principal/token ngẫu nhiên theo thiết bị và backend riêng. Device chỉ publish telemetry/event/response của mình và subscribe command/event-ack của mình. Backend subscriber được cấp ba wildcard channel cụ thể. Chặn publish trái quyền, retain transient, subscribe chéo và xác thực với credential của device khác. SIM prefix bị chặn ngoài profile staging trong ASP.NET và ở Worker. Không công bố giá trị xác thực. Broker và DB chỉ bind địa chỉ loopback trong script.

Test owner có hai nhà, lịch sử/alert chéo tenant bị từ chối, chuyển phòng audit và từ chối chuyển sang nhà khác; monitor SignalR không phát hiện bản tin chéo trong kịch bản. Prototype có membership cấp nhà. Grant chi tiết dưới phòng/device, giới hạn user tại nơi load lớn, TLS và secret store dành cho staging triển khai thuộc bước kế tiếp.
