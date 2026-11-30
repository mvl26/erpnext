# Tích hợp Jira vào ERP Miyano (giai đoạn 1: một chiều ERP → Jira)

- Ticket: Tích hợp Jira (PROJ-0063) · Ngày: 30/11/2026
- Phạm vi:
  - Kết nối Jira Cloud.
  - Tạo issue Jira từ **Task** và **HD Ticket**.
  - Lưu mã issue, link và trạng thái lên chứng từ ERP.
  - Cập nhật trạng thái theo lịch và bằng nút bấm.
- Chưa làm: đồng bộ hai chiều (sửa nội dung, comment, file đính kèm), webhook.

## Thành phần

| Thành phần | Vị trí |
|---|---|
| Cấu hình kết nối **Jira Settings** (Single) | `erpnext/erpnext_integrations/doctype/jira_settings/` |
| Hàm gọi API dùng chung `jira_request()` | `jira_settings.py` |
| Tạo issue / làm mới trạng thái / job định kỳ | `erpnext/erpnext_integrations/jira_issue.py` |
| Field + nút Jira trên HD Ticket (Custom Field + HD Form Script) | `erpnext/erpnext_integrations/jira_helpdesk.py` |
| Field Jira trên Task | `erpnext/projects/doctype/task/task.json` |
| Nút Jira trên form Task | `erpnext/projects/doctype/task/task.js` |
| Job 15 phút + after_migrate | `erpnext/hooks.py` |
| Vai trò **Jira Manager** / **Jira User** và quyền | `erpnext/access/permissions/matrix/` (`roles.json`, `doctypes_erpnext_setup.json`, `doctypes_erpnext_finance.json`, `reports_ui.json`) |
| Test | `jira_settings/test_jira_settings.py`, `erpnext_integrations/tests/` |

## Thiết kế chính

**Xác thực**
- Basic Auth bằng `email` và `API token`. Token thay cho mật khẩu, nên quyền trên Jira đúng bằng quyền của tài khoản tạo token.
- Khi chạy thật, dùng tài khoản riêng (bot) và chỉ cấp quyền vào các project cần dùng.
- Token lưu trong field `Password`, Frappe mã hóa và code đọc bằng `get_password()`. Token không nằm trong mã nguồn hay log.

**Dữ liệu gửi sang Jira (danh sách trắng)**
- Tiêu đề, mô tả, hạn (Task: `exp_end_date`, HD Ticket: `resolution_by`) và mức ưu tiên. Mức Urgent đổi thành Highest bên Jira.
- Thêm nhãn `erp-<doctype>-<name>` và một dòng truy vết ở cuối mô tả.
- Không gửi người gửi ticket, khách hàng, hội thoại, giá hay chi phí.

**Chống tạo trùng (3 lớp)**
1. Chứng từ đã có `jira_issue_key` thì từ chối tạo thêm.
2. Khóa dòng chứng từ (`FOR UPDATE`) trong lúc gọi Jira.
3. Trước khi tạo, tìm issue theo nhãn. Nếu lần trước bị timeout nhưng Jira đã tạo xong thì gắn lại issue cũ, không tạo mới.

**Trạng thái**
- Nút **Làm mới** trên chứng từ.
- Job 15 phút một lần (`sync_jira_statuses`): mỗi lô gửi một câu JQL `key in (...)` gồm 50 issue, bỏ qua chứng từ đã đóng.
- Nếu một issue đã bị xóa trên Jira làm lỗi cả lô, job chuyển sang lấy từng issue một.

**Project không cho đặt priority**
- Jira trả lỗi 400 về priority thì ERP thử tạo lại một lần, lần này không gửi priority.

**Nhật ký**
- Mỗi lần tạo hoặc gắn issue, ERP thêm một dòng Info comment trên chứng từ, kèm tên người thao tác.
- Lỗi được ghi vào **Error Log**: "Jira create issue failed" khi tạo issue, "Jira status sync failed" khi đồng bộ trạng thái.

## Triển khai

Chạy trên bench (`/home/miyano/frappe-bench`):
1. Kéo code mới về.
2. `bench --site miyano migrate`. Lệnh này dựng field Jira trên Task; nếu site có helpdesk thì dựng cả field Jira trên HD Ticket và HD Form Script "Miyano Jira Actions".
3. `bench build --app erpnext`
4. `bench --site miyano clear-cache`

Sau đó cấu hình:
1. Vào **Jira Settings** (chỉ Administrator và người có vai trò **Jira Manager** sửa được), tick Enabled.
2. Nhập Site URL, email của tài khoản bot, API token và ngày hết hạn token.
3. Nhập **Default Project Key** và **Default Issue Type**.
4. Bấm Save, rồi bấm **Test Connection**.

## Hướng dẫn sử dụng

**Task (Desk)**
1. Mở Task, bấm menu **Jira → Tạo issue Jira**. Kiểm tra Project Key rồi bấm **Tạo**.
2. Sau khi tạo, menu Jira có **Mở <mã issue>** và **Làm mới trạng thái**. Vùng **Jira** cuối form hiện mã issue, link, trạng thái và thời điểm đồng bộ.

**HD Ticket (trang /helpdesk)**
1. Trên đầu trang ticket có nút **Tạo issue Jira**. Bấm vào, xác nhận, ERP tạo issue trong project mặc định.
2. Sau khi tạo, nút đổi thành **Jira <mã> · <trạng thái>** (bấm để mở Jira) và **Làm mới Jira**.

**Lưu ý:** issue mới tạo nằm ở **Backlog** nếu project Jira dùng Scrum. Muốn issue lên board thì kéo vào sprint.

## Phân quyền

| Vai trò | Được làm |
|---|---|
| **Jira Manager** | Sửa Jira Settings, Test Connection, nút "Đồng bộ từ Jira"; xem Jira Issue; tạo issue / làm mới |
| **Jira User** | Nút "Tạo issue Jira" / "Làm mới" trên Task và HD Ticket; xem Jira Issue |
| Projects User / Manager | Xem Jira Issue và trang Jira; thấy link mở issue nhưng không tạo được |
| Khác | Không thấy nút Jira, không vào được Jira Settings |

Cấp quyền: Administrator mở **User** → tab **Roles & Permissions** → tick **Jira Manager** / **Jira User** → Save. Lưu ý: user có **Role Profile** thì vai trò bị đặt lại theo profile khi lưu — bỏ profile hoặc thêm vai trò vào profile (ma trận `roles.json`).

## Xử lý sự cố (IT)

| Hiện tượng / thông báo | Nguyên nhân | Cách xử lý |
|---|---|---|
| "Email hoặc API token không đúng…" (401) | Token sai, hết hạn hoặc bị thu hồi | Tạo token mới tại id.atlassian.com → Bảo mật → Token API, cập nhật Jira Settings, bấm Test Connection |
| "Tài khoản không có quyền…" (403) | Tài khoản bot chưa được thêm vào project | Thêm tài khoản bot vào project trên Jira với quyền Browse và Create |
| "Không tìm thấy trên Jira" (404) | Sai Site URL hoặc sai mã issue | Site URL chỉ dạng `https://<site>.atlassian.net`; kiểm tra issue còn tồn tại không |
| "Jira từ chối dữ liệu gửi sang. …" (400) | Project bắt buộc trường khác, hoặc sai tên issue type | Đọc tên trường trong thông báo, sửa Default Issue Type hoặc cấu hình màn hình tạo issue của project |
| "Jira đang giới hạn tần suất gọi" (429) | Gọi quá nhiều trong thời gian ngắn | Đợi vài phút, job định kỳ sẽ tự chạy lại |
| Hết thời gian chờ / không kết nối được | Server ERP không ra được Internet | Kiểm tra mạng và proxy ra `*.atlassian.net` |
| Trạng thái trên ERP lệch với Jira | Scheduler tắt, hoặc chưa tới chu kỳ 15 phút | `bench --site miyano scheduler status`; bấm Làm mới trên chứng từ; xem Error Log "Jira status sync failed" |
| Không thấy nút Jira | Jira Settings chưa Enabled, người dùng thiếu vai trò **Jira User**, hoặc không có quyền ghi chứng từ | Bật Enabled; gán vai trò Jira User (User → Roles & Permissions); với Helpdesk kiểm tra HD Form Script "Miyano Jira Actions" còn Enabled |
| Đã có issue nhưng muốn tạo lại | ERP chặn tạo trùng | Xóa trắng các field Jira trên chứng từ (System Manager), đổi hoặc xóa nhãn `erp-…` trên issue cũ, rồi tạo lại |

**Token có hạn.** Token hiện tại hết hạn ngày 30/11/2027. Phải đổi token trước ngày ghi ở ô Token Expiry trong Jira Settings.
