# `app_name` is the bench/site install key — it is written into `installed_apps`,
# module paths and fixtures. Renaming it would break site `miyano`, so it stays.
app_name = "erpnext"
app_title = "Miyano ERP"
app_publisher = "Công ty TNHH Miyano Việt Nam"
app_description = """Hệ thống ERP nội bộ Miyano — thiết bị & vật tư y tế, kế toán VN (TT99)"""
app_icon = "fa fa-th"
app_color = "#e74c3c"
app_email = "info@miyano.com.vn"
app_license = "Nội bộ — Công ty TNHH Miyano Việt Nam, không phát hành công khai"
# Logo cố định của Miyano ERP (navbar Desk, trang đăng nhập, nút về ERP trong Raven); chỉ
# thay bằng Website Settings > App Logo. Frappe tự chọn logo không đáng tin khi có nhiều
# app khai `app_logo_url` — xem erpnext/utilities/branding.py.
app_logo_url = "/assets/erpnext/images/miyano-logo.png"


add_to_apps_screen = [
	{
		"name": "erpnext",
		"logo": "/assets/erpnext/images/miyano-logo.png",
		"title": "Miyano ERP",
		"route": "/app/home",
		"has_permission": "erpnext.check_app_permission",
	}
]

develop_version = "15.x.x-develop"

app_include_js = "erpnext.bundle.js"
app_include_css = "erpnext.bundle.css"
web_include_js = "erpnext-web.bundle.js"
web_include_css = "erpnext-web.bundle.css"
email_css = "email_erpnext.bundle.css"

doctype_js = {
	"Address": "public/js/address.js",
	# Hóa đơn điện tử (đặc tả Fast bản 3.0): nút tạo nằm trên hóa đơn bán — chứng
	# từ nguồn duy nhất. Phiếu giao chỉ còn phần xem, không có nút tạo.
	"Sales Invoice": "public/js/einvoice/sales_invoice.js",
	"Delivery Note": [
		"public/js/einvoice/delivery_note.js",
		"public/js/warehouse_operations/delivery_note.js",
	],
	"Communication": "public/js/communication.js",
	"Event": "public/js/event.js",
	"Newsletter": "public/js/newsletter.js",
	"Contact": "public/js/contact.js",
	# Mở rộng Warehouse theo vị trí — thêm nút vào phiếu kho mà không phải sửa
	# `stock/doctype/warehouse/warehouse.js` của upstream (bớt một điểm xung đột
	# mỗi lần merge). Mất dòng này thì phiếu kho trông vẫn bình thường, chỉ là
	# không còn đường vào quản lý vị trí — `warehouse_operations/tests/test_giao_dien.py`
	# khoá việc đó.
	"Warehouse": "public/js/warehouse_operations/warehouse.js",
	# Nút "In nhãn" trên form lô (khối C §6.5) — in LẠI con tem của một lô khi
	# tem rách hoặc thùng bị tách. Mất dòng này thì form `Batch` trông vẫn bình
	# thường, chỉ là không còn nút In nhãn, và KHÔNG GÌ BÁO —
	# `warehouse_operations/tests/test_giao_dien.py::TestNutTrenPhieuLo` khoá việc đó.
	#
	# Đây là khoá "Batch" trong `doctype_js`. `doc_events` bên dưới CŨNG có một
	# khoá "Batch" (móc NCC + kiểm ký tự lô) — hai dict KHÁC NHAU, đừng nhầm, và
	# đừng tạo khoá "Batch" thứ hai trong bất kỳ dict nào: khoá sau nuốt khoá
	# trước trong im lặng, dự án đã dính đúng việc này.
	"Batch": "public/js/warehouse_operations/batch.js",
	# Hai lối vào chủ đầu tư đòi sau khi thử luồng thật 17/09/2026: nút "Nhập lô &
	# in nhãn" trên phiếu nhập, và chỗ gán vị trí ngay trên form mặt hàng. Mất một
	# trong hai dòng này thì form vẫn trông bình thường, chỉ là mất đường vào —
	# `warehouse_operations/tests/test_giao_dien.py` khoá việc đó.
	"Purchase Receipt": "public/js/warehouse_operations/purchase_receipt.js",
	"Item": "public/js/warehouse_operations/item.js",
}
doctype_list_js = {
	"Code List": [
		"edi/doctype/code_list/code_list_import.js",
	],
	"Common Code": [
		"edi/doctype/code_list/code_list_import.js",
	],
}

override_doctype_class = {"Address": "erpnext.accounts.custom.address.ERPNextAddress"}

override_whitelisted_methods = {"frappe.www.contact.send_message": "erpnext.templates.utils.send_message"}

welcome_email = "erpnext.setup.utils.welcome_email"

# setup wizard
setup_wizard_requires = "assets/erpnext/js/setup_wizard.js"
setup_wizard_stages = "erpnext.setup.setup_wizard.setup_wizard.get_setup_stages"
setup_wizard_complete = "erpnext.setup.setup_wizard.setup_wizard.setup_demo"
setup_wizard_test = "erpnext.setup.setup_wizard.test_setup_wizard.run_setup_wizard_test"

before_install = [
	"erpnext.setup.install.check_frappe_version",
]
after_install = "erpnext.setup.install.after_install"

# after_migrate chỉ giữ CẤU TRÚC mà code cần (custom field, vai trò, cache), KHÔNG tạo
# bù dữ liệu nghiệp vụ (phòng ban, điểm thông báo, mẫu email, mẫu câu, cài đặt): những
# thứ đó gieo MỘT lần lúc dựng site/tạo công ty đầu tiên, rồi người dùng sửa thế nào thì
# giữ nguyên. Quyết định 10/11/2026 — tạo bù mỗi lần migrate đã đẻ phòng `Kho - M` trùng
# với phòng kho người dùng đã đặt tên riêng. Dữ liệu mặc định MỚI cần một patch.
after_migrate = [
	"erpnext.einvoice.setup.after_migrate",
	"erpnext.supply_notification.setup.after_migrate",
	# Dựng lại lft/rgt của Storage Location nếu còn bản ghi thiếu toạ độ và an
	# toàn để làm (không ô nào đang `disabled`). MẤT DÒNG NÀY: patch
	# `v15_0.dung_lai_cay_vi_tri` (chạy đúng MỘT LẦN, patches.txt) vẫn còn,
	# nhưng nếu patch đó gặp `disabled=1` và bỏ qua, sẽ KHÔNG BAO GIỜ tự thử
	# lại — cây vĩnh viễn thiếu toạ độ, "thừa kế disabled xuống cả nhánh" và
	# "lấy hàng theo phạm vi" nằm im mãi mãi, âm thầm, không ai biết. Dòng này
	# là cơ chế HỘI TỤ LẠI ở mọi lần migrate sau — mất nó thì mất luôn khả năng
	# tự phục hồi đó. `erpnext.warehouse_operations.tests.test_app_khoi_dong` khoá việc
	# này còn trong danh sách.
	"erpnext.warehouse_operations.vitri.cay.dam_bao_cay_da_dung",
	# vai trò Jira Manager / Jira User (site tắt RBAC vẫn cần) — trước RBAC sync
	"erpnext.erpnext_integrations.jira_setup.ensure_roles",
	# field Jira + nút Jira (HD Form Script) trên HD Ticket — bỏ qua nếu chưa cài helpdesk
	"erpnext.erpnext_integrations.jira_helpdesk.after_migrate",
	# PHẢI Ở CUỐI: đồng bộ phân quyền RBAC (cờ `mvl_rbac_enabled`, tắt thì không làm gì).
	"erpnext.access.permissions.sync.after_migrate",
]

# Vai trò Jira phải có trước khi migrate đồng bộ JSON của Jira Settings / Jira Issue /
# Workspace Jira (các dòng quyền trỏ tới vai trò đó).
before_migrate = ["erpnext.erpnext_integrations.jira_setup.ensure_roles"]

boot_session = "erpnext.startup.boot.boot_session"
notification_config = "erpnext.startup.notifications.get_notification_config"
get_help_messages = "erpnext.utilities.activation.get_help_messages"
leaderboards = "erpnext.startup.leaderboard.get_leaderboards"
filters_config = "erpnext.startup.filters.get_filters_config"
additional_print_settings = "erpnext.controllers.print_settings.get_print_settings"

on_session_creation = "erpnext.portal.utils.create_customer_or_supplier"

# Chèn nút "Về ERP" vào trang Raven toàn trang (/raven/...): trang Raven không nạp JS
# của Desk, và chèn ở đây thì không phải sửa/build lại app Raven.
after_request = ["erpnext.utilities.raven.add_back_to_erp_button"]

treeviews = [
	"Account",
	"Cost Center",
	"Warehouse",
	"Item Group",
	"Customer Group",
	"Supplier Group",
	"Sales Person",
	"Territory",
	"Department",
]

demo_master_doctypes = [
	"item_group",
	"item",
	"customer_group",
	"supplier_group",
	"customer",
	"supplier",
]
demo_transaction_doctypes = [
	"purchase_order",
	"sales_order",
]

jinja = {
	"methods": [
		"erpnext.stock.serial_batch_bundle.get_serial_or_batch_nos",
		"erpnext.regional.vietnam.utils.so_thanh_chu",
	],
}

# website
webform_list_context = "erpnext.controllers.website_list_for_contact.get_webform_list_context"

calendars = ["Task", "Work Order", "Sales Order", "Holiday List", "ToDo"]

website_generators = ["BOM", "Sales Partner"]

website_context = {
	"favicon": "/assets/erpnext/images/miyano-favicon.png",
	"splash_image": "/assets/erpnext/images/miyano-logo.png",
}

# Logo trang đăng nhập (chạy sau get_context của trang)
update_website_context = ["erpnext.utilities.branding.set_login_logo"]

# nosemgrep
website_route_rules = [
	{"from_route": "/orders", "to_route": "Sales Order"},
	{
		"from_route": "/orders/<path:name>",
		"to_route": "order",
		"defaults": {"doctype": "Sales Order", "parents": [{"label": "Orders", "route": "orders"}]},
	},
	{"from_route": "/invoices", "to_route": "Sales Invoice"},
	{
		"from_route": "/invoices/<path:name>",
		"to_route": "order",
		"defaults": {
			"doctype": "Sales Invoice",
			"parents": [{"label": "Invoices", "route": "invoices"}],
		},
	},
	{"from_route": "/supplier-quotations", "to_route": "Supplier Quotation"},
	{
		"from_route": "/supplier-quotations/<path:name>",
		"to_route": "order",
		"defaults": {
			"doctype": "Supplier Quotation",
			"parents": [{"label": "Supplier Quotation", "route": "supplier-quotations"}],
		},
	},
	{"from_route": "/purchase-orders", "to_route": "Purchase Order"},
	{
		"from_route": "/purchase-orders/<path:name>",
		"to_route": "order",
		"defaults": {
			"doctype": "Purchase Order",
			"parents": [{"label": "Purchase Order", "route": "purchase-orders"}],
		},
	},
	{"from_route": "/purchase-invoices", "to_route": "Purchase Invoice"},
	{
		"from_route": "/purchase-invoices/<path:name>",
		"to_route": "order",
		"defaults": {
			"doctype": "Purchase Invoice",
			"parents": [{"label": "Purchase Invoice", "route": "purchase-invoices"}],
		},
	},
	{"from_route": "/quotations", "to_route": "Quotation"},
	{
		"from_route": "/quotations/<path:name>",
		"to_route": "order",
		"defaults": {
			"doctype": "Quotation",
			"parents": [{"label": "Quotations", "route": "quotations"}],
		},
	},
	{"from_route": "/shipments", "to_route": "Delivery Note"},
	{
		"from_route": "/shipments/<path:name>",
		"to_route": "order",
		"defaults": {
			"doctype": "Delivery Note",
			"parents": [{"label": "Shipments", "route": "shipments"}],
		},
	},
	{"from_route": "/rfq", "to_route": "Request for Quotation"},
	{
		"from_route": "/rfq/<path:name>",
		"to_route": "rfq",
		"defaults": {
			"doctype": "Request for Quotation",
			"parents": [{"label": "Request for Quotation", "route": "rfq"}],
		},
	},
	{"from_route": "/addresses", "to_route": "Address"},
	{
		"from_route": "/addresses/<path:name>",
		"to_route": "addresses",
		"defaults": {"doctype": "Address", "parents": [{"label": "Addresses", "route": "addresses"}]},
	},
	{"from_route": "/boms", "to_route": "BOM"},
	{"from_route": "/timesheets", "to_route": "Timesheet"},
	{"from_route": "/material-requests", "to_route": "Material Request"},
	{
		"from_route": "/material-requests/<path:name>",
		"to_route": "material_request_info",
		"defaults": {
			"doctype": "Material Request",
			"parents": [{"label": "Material Request", "route": "material-requests"}],
		},
	},
	{"from_route": "/project", "to_route": "Project"},
	{"from_route": "/tasks", "to_route": "Task"},
]

standard_portal_menu_items = [
	{"title": "Projects", "route": "/project", "reference_doctype": "Project", "role": "Customer"},
	{
		"title": "Request for Quotations",
		"route": "/rfq",
		"reference_doctype": "Request for Quotation",
		"role": "Supplier",
	},
	{
		"title": "Supplier Quotation",
		"route": "/supplier-quotations",
		"reference_doctype": "Supplier Quotation",
		"role": "Supplier",
	},
	{
		"title": "Purchase Orders",
		"route": "/purchase-orders",
		"reference_doctype": "Purchase Order",
		"role": "Supplier",
	},
	{
		"title": "Purchase Invoices",
		"route": "/purchase-invoices",
		"reference_doctype": "Purchase Invoice",
		"role": "Supplier",
	},
	{
		"title": "Quotations",
		"route": "/quotations",
		"reference_doctype": "Quotation",
		"role": "Customer",
	},
	{
		"title": "Orders",
		"route": "/orders",
		"reference_doctype": "Sales Order",
		"role": "Customer",
	},
	{
		"title": "Invoices",
		"route": "/invoices",
		"reference_doctype": "Sales Invoice",
		"role": "Customer",
	},
	{
		"title": "Shipments",
		"route": "/shipments",
		"reference_doctype": "Delivery Note",
		"role": "Customer",
	},
	{"title": "Issues", "route": "/issues", "reference_doctype": "Issue", "role": "Customer"},
	{"title": "Addresses", "route": "/addresses", "reference_doctype": "Address"},
	{
		"title": "Timesheets",
		"route": "/timesheets",
		"reference_doctype": "Timesheet",
		"role": "Customer",
	},
	{"title": "Newsletter", "route": "/newsletters", "reference_doctype": "Newsletter"},
	{
		"title": "Material Request",
		"route": "/material-requests",
		"reference_doctype": "Material Request",
		"role": "Customer",
	},
	{"title": "Appointment Booking", "route": "/book_appointment"},
]

default_roles = [
	{"role": "Customer", "doctype": "Contact", "email_field": "email_id"},
	{"role": "Supplier", "doctype": "Contact", "email_field": "email_id"},
]

sounds = [
	{"name": "incoming-call", "src": "/assets/erpnext/sounds/incoming-call.mp3", "volume": 0.2},
	{"name": "call-disconnect", "src": "/assets/erpnext/sounds/call-disconnect.mp3", "volume": 0.2},
]

has_upload_permission = {"Employee": "erpnext.setup.doctype.employee.employee.has_upload_permission"}

has_website_permission = {
	"Sales Order": "erpnext.controllers.website_list_for_contact.has_website_permission",
	"Quotation": "erpnext.controllers.website_list_for_contact.has_website_permission",
	"Sales Invoice": "erpnext.controllers.website_list_for_contact.has_website_permission",
	"Supplier Quotation": "erpnext.controllers.website_list_for_contact.has_website_permission",
	"Purchase Order": "erpnext.controllers.website_list_for_contact.has_website_permission",
	"Purchase Invoice": "erpnext.controllers.website_list_for_contact.has_website_permission",
	"Material Request": "erpnext.controllers.website_list_for_contact.has_website_permission",
	"Delivery Note": "erpnext.controllers.website_list_for_contact.has_website_permission",
	"Issue": "erpnext.support.doctype.issue.issue.has_website_permission",
	"Timesheet": "erpnext.controllers.website_list_for_contact.has_website_permission",
	"Project": "erpnext.controllers.website_list_for_contact.has_website_permission",
}

before_tests = "erpnext.setup.utils.before_tests"


period_closing_doctypes = [
	"Sales Invoice",
	"Purchase Invoice",
	"Journal Entry",
	"Bank Clearance",
	"Stock Entry",
	"Dunning",
	"Invoice Discounting",
	"Payment Entry",
	"Period Closing Voucher",
	"Process Deferred Accounting",
	"Asset",
	"Asset Capitalization",
	"Asset Repair",
	"Delivery Note",
	"Landed Cost Voucher",
	"Purchase Receipt",
	"Stock Reconciliation",
	"Subcontracting Receipt",
]

# Phạm vi hồ sơ nhân sự [e]/[d] của RBAC (H8 — `erpnext/access/scope.py`; cờ `mvl_rbac_enabled`, tắt thì không
# làm gì). Ghi cứng từng DocType có ô [e]/[d] trong ma trận vì hooks.py không được import `erpnext.access`;
# `erpnext.access.tests.test_matrix_data.test_every_scoped_doctype_is_hooked` giữ hai danh sách khớp nhau.
# Hook `has_permission` chỉ trả False hoặc None, không bao giờ True (R-2) để không che hook của app khác.
permission_query_conditions = {
	"Appraisal": "erpnext.access.scope.query_conditions",
	"Attendance": "erpnext.access.scope.query_conditions",
	"Attendance Request": "erpnext.access.scope.query_conditions",
	"Business Trip": "erpnext.access.scope.query_conditions",
	"Compensatory Leave Request": "erpnext.access.scope.query_conditions",
	"Employee": "erpnext.access.scope.query_conditions",
	"Employee Advance": "erpnext.access.scope.query_conditions",
	"Employee Benefit Application": "erpnext.access.scope.query_conditions",
	"Employee Benefit Claim": "erpnext.access.scope.query_conditions",
	"Employee Checkin": "erpnext.access.scope.query_conditions",
	"Employee Onboarding": "erpnext.access.scope.query_conditions",
	"Employee Other Income": "erpnext.access.scope.query_conditions",
	"Employee Performance Feedback": "erpnext.access.scope.query_conditions",
	"Employee Promotion": "erpnext.access.scope.query_conditions",
	"Employee Separation": "erpnext.access.scope.query_conditions",
	"Employee Skill Map": "erpnext.access.scope.query_conditions",
	"Employee Tax Exemption Declaration": "erpnext.access.scope.query_conditions",
	"Employee Tax Exemption Proof Submission": "erpnext.access.scope.query_conditions",
	"Employee Transfer": "erpnext.access.scope.query_conditions",
	"Exit Interview": "erpnext.access.scope.query_conditions",
	"Expense Claim": "erpnext.access.scope.query_conditions",
	"Goal": "erpnext.access.scope.query_conditions",
	"Job Requisition": "erpnext.access.scope.query_conditions",
	"Leave Allocation": "erpnext.access.scope.query_conditions",
	"Leave Application": "erpnext.access.scope.query_conditions",
	"Leave Encashment": "erpnext.access.scope.query_conditions",
	"Leave Ledger Entry": "erpnext.access.scope.query_conditions",
	"Leave Policy Assignment": "erpnext.access.scope.query_conditions",
	"Monthly Attendance Sheet": "erpnext.access.scope.query_conditions",
	"Salary Slip": "erpnext.access.scope.query_conditions",
	"Shift Assignment": "erpnext.access.scope.query_conditions",
	"Shift Request": "erpnext.access.scope.query_conditions",
	"Shift Schedule Assignment": "erpnext.access.scope.query_conditions",
	"Staffing Plan": "erpnext.access.scope.query_conditions",
	"Timesheet": "erpnext.access.scope.query_conditions",
	# H1 — Contract theo `party_type` (`erpnext/access/contract_scope.py`), không phải [e]/[d]
	"Contract": "erpnext.access.contract_scope.query_conditions",
}

has_permission = {
	"Appraisal": "erpnext.access.scope.has_permission",
	"Attendance": "erpnext.access.scope.has_permission",
	"Attendance Request": "erpnext.access.scope.has_permission",
	"Business Trip": "erpnext.access.scope.has_permission",
	"Compensatory Leave Request": "erpnext.access.scope.has_permission",
	"Employee": "erpnext.access.scope.has_permission",
	"Employee Advance": "erpnext.access.scope.has_permission",
	"Employee Benefit Application": "erpnext.access.scope.has_permission",
	"Employee Benefit Claim": "erpnext.access.scope.has_permission",
	"Employee Checkin": "erpnext.access.scope.has_permission",
	"Employee Onboarding": "erpnext.access.scope.has_permission",
	"Employee Other Income": "erpnext.access.scope.has_permission",
	"Employee Performance Feedback": "erpnext.access.scope.has_permission",
	"Employee Promotion": "erpnext.access.scope.has_permission",
	"Employee Separation": "erpnext.access.scope.has_permission",
	"Employee Skill Map": "erpnext.access.scope.has_permission",
	"Employee Tax Exemption Declaration": "erpnext.access.scope.has_permission",
	"Employee Tax Exemption Proof Submission": "erpnext.access.scope.has_permission",
	"Employee Transfer": "erpnext.access.scope.has_permission",
	"Exit Interview": "erpnext.access.scope.has_permission",
	"Expense Claim": "erpnext.access.scope.has_permission",
	"Goal": "erpnext.access.scope.has_permission",
	"Job Requisition": "erpnext.access.scope.has_permission",
	"Leave Allocation": "erpnext.access.scope.has_permission",
	"Leave Application": "erpnext.access.scope.has_permission",
	"Leave Encashment": "erpnext.access.scope.has_permission",
	"Leave Ledger Entry": "erpnext.access.scope.has_permission",
	"Leave Policy Assignment": "erpnext.access.scope.has_permission",
	"Monthly Attendance Sheet": "erpnext.access.scope.has_permission",
	"Salary Slip": "erpnext.access.scope.has_permission",
	"Shift Assignment": "erpnext.access.scope.has_permission",
	"Shift Request": "erpnext.access.scope.has_permission",
	"Shift Schedule Assignment": "erpnext.access.scope.has_permission",
	"Staffing Plan": "erpnext.access.scope.has_permission",
	"Timesheet": "erpnext.access.scope.has_permission",
	"Contract": "erpnext.access.contract_scope.has_permission",
}

doc_events = {
	# Thông báo chuỗi cung ứng: BỐN móc duy nhất cho mọi chứng từ. Điểm thông báo
	# nay là dữ liệu cấu hình, nên danh sách DocType không còn nằm trong code —
	# `registry.has_points` (một lần đọc cache) cho bộ máy thoát ngay với DocType
	# không có điểm. `on_change` chứ không phải `on_update`: ERPNext ghi các trường
	# trạng thái bằng `db_set`, mà `db_set` chỉ chạy `on_change`.
	#
	# Chốt chặn workflow RBAC (H5, H10, H11 — `erpnext/access/workflow_guard.py`; cờ `mvl_rbac_enabled`,
	# tắt thì không làm gì): `before_validate` chạy TRƯỚC controller (R-15), `validate` phải ở CUỐI list
	# để thấy tổng tiền đã tính lại (R-16), `on_change` ghi dấu duyệt cho H10 (R-18), `before_cancel` đặt
	# state Đã hủy (frappe bỏ qua bước này khi hủy).
	"*": {
		"before_validate": ["erpnext.access.workflow_guard.before_validate"],
		"validate": [
			"erpnext.support.doctype.service_level_agreement.service_level_agreement.apply",
			"erpnext.setup.doctype.transaction_deletion_record.transaction_deletion_record.check_for_running_deletion_job",
			"erpnext.access.workflow_guard.validate",
		],
		"before_submit": ["erpnext.access.workflow_guard.before_submit"],
		"before_cancel": ["erpnext.access.workflow_guard.before_cancel"],
		"after_insert": "erpnext.supply_notification.events.after_insert",
		"on_submit": "erpnext.supply_notification.events.on_submit",
		"on_cancel": "erpnext.supply_notification.events.on_cancel",
		"on_change": [
			"erpnext.supply_notification.events.on_change",
			"erpnext.access.workflow_guard.on_change",
		],
	},
	# H9 — share Task / Job Applicant / Interview / Training Program / Training Event cho người được giao
	# (`erpnext/access/assign_share.py`; Assign To huỷ là ToDo sang Cancelled nên cần cả `on_update`).
	"ToDo": {
		"after_insert": ["erpnext.access.assign_share.on_todo_change"],
		"on_update": ["erpnext.access.assign_share.on_todo_change"],
		"on_trash": ["erpnext.access.assign_share.on_todo_change"],
	},
	"Item": {
		"validate": [
			"erpnext.tbyt.item_hooks.require_authorization_for_medical_item",
			"erpnext.tbyt.item_hooks.warn_about_missing_documents",
		],
		# Đổi mã một Item phải kéo theo `name` của bản ghi gán vị trí, vì doctype
		# đó dùng `autoname: field:vat_tu` — `name` là nguồn sự thật, không phải
		# trường. Mất dòng này thì đổi mã mặt hàng làm gán vị trí ÂM THẦM trỏ về mã
		# cũ ở lần lưu kế tiếp (`_sync_autoname_field`, base_document.py:1027):
		# không lỗi, không dấu vết, chỉ là gợi ý xếp hàng biến mất.
		# `warehouse_operations/tests/test_app_khoi_dong.py` khoá việc này.
		"after_rename": "erpnext.warehouse_operations.vitri.gan.doi_ten_theo_mat_hang",
	},
	tuple(period_closing_doctypes): {
		"validate": "erpnext.accounts.doctype.accounting_period.accounting_period.validate_accounting_period_on_doc_save",
	},
	# Mở rộng Warehouse theo vị trí (module "Warehouse Operations"). MỘT móc duy nhất cho
	# cả tầng vị trí: `stock_ledger.py` tạo mọi Stock Ledger Entry qua
	# `make_entry()` -> `sle.submit()`, kể cả đường huỷ chứng từ (ERPNext ghi
	# thêm dòng đảo dấu rồi mới cờ dòng cũ). Nhờ vậy không phải móc vào 8 doctype
	# chứng từ, và doctype nào ERPNext thêm về sau cũng tự động được bắt.
	#
	# ĐÂY LÀ DÒNG DỄ MẤT NHẤT khi merge ERPNext bản mới. Giải xung đột sai ở đây
	# thì hệ vẫn chạy, chứng từ vẫn ghi được, chỉ là không ô nào được ghi sổ nữa
	# — hỏng trong im lặng. `warehouse_operations/tests/test_app_khoi_dong.py` khoá việc này.
	"Stock Ledger Entry": {
		"on_submit": "erpnext.warehouse_operations.vitri.hook_sle.ghi_so_vi_tri",
	},
	# Lô sinh từ hộp thoại lô sẵn có của ERPNext không mang NCC. Spec khối C §4.3
	# chọn vá dữ liệu thay vì chặn đường đó, vì `Batch` dùng chung với nhiều luồng
	# kho khác. `warehouse_operations/tests/test_lo_ncc.py` khoá việc này.
	"Batch": {
		"before_insert": "erpnext.warehouse_operations.vitri.lo_ncc.dien_ncc_tu_chung_tu",
		# Thêm vào ĐÚNG dict con đã có ở trên, KHÔNG tạo khoá "Batch" thứ hai:
		# khoá sau nuốt khoá trước trong im lặng và móc NCC sẽ biến mất mà
		# không ai thấy.
		"validate": [
			"erpnext.warehouse_operations.vitri.ma_vach.kiem_ky_tu_lo",
			# Lô tạo ngoài `Batch Entry` lấy mã lô làm số lô (spec tách số lô 19/10/2026).
			"erpnext.warehouse_operations.vitri.lo_ncc.dien_so_lo_neu_trong",
		],
	},
	# Kho đã bật quản lý vị trí: số lô phải đến từ phiếu nhập lô, không gõ tay trên
	# phiếu nhập. Chủ đầu tư chốt 17/09/2026 sau khi phiếu MAT-PRE-2026-00008 được
	# duyệt với số lô `17/09/2026` gõ thẳng vào ô lô chuẩn — mất số lô NCC, không có
	# tem. Đây là khoá CHUỖI "Purchase Receipt"; khối cuối `doc_events` có một khoá
	# TUPLE chứa "Purchase Receipt" (thông báo chuỗi cung ứng) — Python coi là hai
	# khoá khác nhau và `frappe.get_doc_hooks()` gộp cả hai, nên không đè nhau.
	# `warehouse_operations/tests/test_loi_vao_nhap_lo.py` khoá việc này.
	"Purchase Receipt": {
		"before_submit": "erpnext.warehouse_operations.vitri.phieu_nhap.chan_lo_go_tay_khi_duyet",
	},
	"Stock Entry": {
		"on_submit": "erpnext.stock.doctype.material_request.material_request.update_completed_and_requested_qty",
		"on_cancel": "erpnext.stock.doctype.material_request.material_request.update_completed_and_requested_qty",
	},
	"User": {
		"after_insert": "frappe.contacts.doctype.contact.contact.update_contact",
		"validate": "erpnext.setup.doctype.employee.employee.validate_employee_role",
		"on_update": [
			"erpnext.setup.doctype.employee.employee.update_user_permissions",
			"erpnext.portal.utils.set_default_role",
			"erpnext.access.audit_mail.on_change",
		],
	},
	# H4 — mail kiểm toán khi đổi phân quyền (`erpnext/access/audit_mail.py`; cờ `mvl_rbac_enabled`, tắt thì không
	# làm gì; im lặng khi đang sync). Has Role là bảng con nên móc này chỉ bắt lần chèn trực tiếp; đổi vai trò của
	# User được phát hiện ở móc User ở trên.
	**{
		doctype: {
			"on_update": "erpnext.access.audit_mail.on_change",
			"on_trash": "erpnext.access.audit_mail.on_change",
		}
		for doctype in (
			"Has Role",
			"Role Profile",
			"Custom DocPerm",
			"Custom Role",
			"User Permission",
			"Workflow",
			"MVL Approval Limits",
		)
	},
	"Email Queue": {
		"before_insert": "erpnext.utilities.email_guard.block_unsubscribed_recipients",
	},
	"Communication": {
		"before_insert": "erpnext.utilities.email_guard.handle_bounce",
		"on_update": [
			"erpnext.support.doctype.service_level_agreement.service_level_agreement.on_communication_update",
			"erpnext.support.doctype.issue.issue.set_first_response_time",
		],
		"after_insert": [
			"erpnext.crm.utils.link_communications_with_prospect",
			"erpnext.crm.utils.update_modified_timestamp",
		],
	},
	"Event": {
		"after_insert": "erpnext.crm.utils.link_events_with_prospect",
	},
	# H2 — giá dòng phải khớp giá chuẩn (dòng nguồn → Blanket Order → Item Price), trừ SM (bán) / PM (mua);
	# trên Sales Order còn tính cờ `mvl_dung_gia_hd` cho WF-SO (`erpnext/access/pricing_guard.py`; cờ
	# `mvl_rbac_enabled`, tắt thì không làm gì). Sales Invoice / Purchase Invoice gắn ở khoá riêng bên dưới.
	"Quotation": {
		"validate": ["erpnext.access.pricing_guard.validate"],
	},
	# "Update Items" trên SO/PO đã duyệt không chạy `validate`: H2 được gọi thẳng trong vòng lặp của
	# `accounts_controller.update_child_qty_rate` (`pricing_guard.check_update_item`), không qua doc_events.
	"Sales Order": {
		"validate": ["erpnext.access.pricing_guard.validate"],
	},
	"Purchase Order": {
		"validate": ["erpnext.access.pricing_guard.validate"],
	},
	"Sales Invoice": {
		"validate": ["erpnext.access.pricing_guard.validate"],
		"on_submit": [
			"erpnext.regional.create_transaction_log",
			"erpnext.regional.italy.utils.sales_invoice_on_submit",
		],
		# Hóa đơn điện tử (mục E1.1): chặn hủy hóa đơn bán khi hóa đơn đã (hoặc có
		# thể đã) tiêu số thật; bản nháp chưa phát hành thì không được khóa việc hủy.
		"before_cancel": "erpnext.einvoice.builder.before_sales_invoice_cancel",
		"on_cancel": [
			"erpnext.regional.italy.utils.sales_invoice_on_cancel",
			"erpnext.einvoice.builder.on_sales_invoice_cancel",
		],
		"on_trash": "erpnext.regional.check_deletion_permission",
	},
	"Purchase Invoice": {
		"validate": [
			"erpnext.regional.united_arab_emirates.utils.update_grand_total_for_rcm",
			"erpnext.regional.united_arab_emirates.utils.validate_returns",
			"erpnext.access.pricing_guard.validate",
		],
	},
	"Payment Entry": {
		# H3 — chỉ dùng Bank Account đã duyệt (`erpnext/access/bank_account_guard.py`; cờ `mvl_rbac_enabled`)
		"validate": ["erpnext.access.bank_account_guard.validate"],
		"on_submit": "erpnext.regional.create_transaction_log",
		"on_trash": "erpnext.regional.check_deletion_permission",
	},
	"Address": {
		"validate": [
			"erpnext.regional.italy.utils.set_state_code",
		],
	},
	"Contact": {
		"on_trash": "erpnext.support.doctype.issue.issue.update_issue",
		"after_insert": "erpnext.telephony.doctype.call_log.call_log.link_existing_conversations",
		"validate": ["erpnext.crm.utils.update_lead_phone_numbers"],
	},
	"Email Unsubscribe": {
		"after_insert": "erpnext.crm.doctype.email_campaign.email_campaign.unsubscribe_recipient"
	},
	"Integration Request": {
		"validate": "erpnext.accounts.doctype.payment_request.payment_request.validate_payment"
	},
	# Chứng từ HĐĐT bản 2.0 trỏ tới phiếu giao bằng một Link, nên mặc định Frappe
	# từ chối hủy phiếu giao khi còn bất kỳ chứng từ nào trỏ tới — kể cả bản nháp.
	# Hook này chỉ chặn khi hóa đơn đã thật sự tiêu số, và nói rõ vì sao. Từ bản
	# 3.0 chỉ còn bảo vệ phiếu giao của các hóa đơn lập theo bản 2.0.
	"Delivery Note": {
		"validate": "erpnext.warehouse_operations.vitri.lay_hang.kiem_phan_bo_khi_luu",
		"before_submit": "erpnext.warehouse_operations.vitri.lay_hang.chan_duyet_chua_lay",
		"on_submit": "erpnext.warehouse_operations.vitri.lay_hang.ghi_cot_vi_tri_khi_duyet",
		"before_cancel": "erpnext.einvoice.builder.before_delivery_note_cancel",
		"on_cancel": "erpnext.einvoice.builder.on_delivery_note_cancel",
	},
}

# Nhật ký HĐĐT là vết kiểm toán, không phải quan hệ nghiệp vụ: nó không được
# khóa việc xóa chính chứng từ mà nó ghi lại. Cùng loại với Version / Activity
# Log / Comment trong danh sách mặc định của Frappe.
ignore_links_on_delete = [
	"Fast EInvoice Log",
	# Nhật ký sự kiện của cổng khách hàng (app miyano_portal) ghi một dòng cho MỌI đơn bán
	# hàng. Là nhật ký, không phải chứng từ: nếu để nó chặn thì không đơn đã hủy nào xoá
	# được (`sales_order.xoa_don_da_huy`). Dòng nhật ký được giữ lại sau khi đơn bị xoá.
	"Portal Nhat Ky Yeu Cau",
	# Nhật ký gửi thông báo chuỗi cung ứng: cùng lý do — mỗi chứng từ có điểm thông báo đều
	# để lại dòng nhật ký trỏ về nó.
	"Supply Notification Dispatch Log",
]

# function should expect the variable and doc as arguments
naming_series_variables = {
	"FY": "erpnext.accounts.utils.parse_naming_series_variable",
}

# On cancel event Payment Entry will be exempted and all linked submittable doctype will get cancelled.
# to maintain data integrity we exempted payment entry. it will un-link when sales invoice get cancelled.
# if payment entry not in auto cancel exempted doctypes it will cancel payment entry.
auto_cancel_exempted_doctypes = [
	"Payment Entry",
	# `Batch Entry` chỉ huỷ được SAU khi phiếu nhập đã huỷ (guard `on_cancel`).
	# Hộp "Cancel All" trên form phiếu nhập huỷ chứng từ liên kết TRƯỚC phiếu
	# gốc, nên để nó huỷ BE là khoá chết cả hai (PNL-2026-00006, 19/10/2026).
	"Batch Entry",
]

scheduler_events = {
	"cron": {
		"0/15 * * * *": [
			"erpnext.manufacturing.doctype.bom_update_log.bom_update_log.resume_bom_cost_update_jobs",
			# kéo trạng thái issue Jira về các chứng từ đã tạo issue (Jira Settings)
			"erpnext.erpnext_integrations.jira_issue.sync_jira_statuses",
			# kéo issue Jira (tạo/sửa trên Jira) về mục Jira Issue
			"erpnext.erpnext_integrations.jira_sync.sync_jira_issues",
		],
		"0/30 * * * *": [
			"erpnext.utilities.doctype.video.video.update_youtube_data",
		],
		"0 8 * * *": [
			"erpnext.debt_reconciliation.tasks.send_due_reminders",
		],
		# Thông báo chuỗi cung ứng: nhắc theo ngày. Cron chạy MỖI GIỜ, hàm tự so với
		# "Giờ chạy hằng ngày" trong Cài đặt thông báo — đổi giờ nhắc là việc của
		# nghiệp vụ trên giao diện, không phải sửa file này rồi deploy (D31).
		"0 * * * *": [
			"erpnext.supply_notification.reminders.run_hourly",
		],
		# HĐĐT: tự tải PDF chính thức khi Fast ký số xong (~1 phút sau phát hành, mục E5 nhánh 7a).
		"* * * * *": [
			"erpnext.einvoice.actions.download_pending_official_pdfs",
		],
		# HĐĐT: quét các hóa đơn còn chờ Cơ quan Thuế (mục E8).
		"0/20 * * * *": [
			"erpnext.einvoice.tax_status.poll_pending_tax_status",
		],
		# Hourly but offset by 30 minutes
		"30 * * * *": [
			"erpnext.accounts.doctype.gl_entry.gl_entry.rename_gle_sle_docs",
		],
		# Daily but offset by 45 minutes
		"45 0 * * *": [
			"erpnext.stock.reorder_item.reorder_item",
		],
	},
	"hourly": [
		"erpnext.erpnext_integrations.doctype.plaid_settings.plaid_settings.automatic_synchronization",
		"erpnext.projects.doctype.project.project.project_status_update_reminder",
		"erpnext.projects.doctype.project.project.hourly_reminder",
		"erpnext.projects.doctype.project.project.collect_project_status",
		"erpnext.debt_reconciliation.tasks.hourly",
	],
	"hourly_long": [
		"erpnext.stock.doctype.repost_item_valuation.repost_item_valuation.repost_entries",
		"erpnext.utilities.bulk_transaction.retry",
	],
	"daily": [
		"erpnext.access.temp_profiles.expire",
		"erpnext.einvoice.doctype.fast_einvoice_log.fast_einvoice_log.delete_old_logs",
		"erpnext.supply_notification.reminders.clear_old_dispatch_logs",
		"erpnext.support.doctype.issue.issue.auto_close_tickets",
		"erpnext.crm.doctype.opportunity.opportunity.auto_close_opportunity",
		"erpnext.controllers.accounts_controller.update_invoice_status",
		"erpnext.accounts.doctype.fiscal_year.fiscal_year.auto_create_fiscal_year",
		"erpnext.projects.doctype.task.task.set_tasks_as_overdue",
		"erpnext.stock.doctype.serial_no.serial_no.update_maintenance_status",
		"erpnext.buying.doctype.supplier_scorecard.supplier_scorecard.refresh_scorecards",
		"erpnext.setup.doctype.company.company.cache_companies_monthly_sales_history",
		"erpnext.assets.doctype.asset.asset.update_maintenance_status",
		"erpnext.assets.doctype.asset.asset.make_post_gl_entry",
		"erpnext.crm.doctype.contract.contract.update_status_for_contracts",
		"erpnext.projects.doctype.project.project.update_project_sales_billing",
		"erpnext.projects.doctype.project.project.send_project_status_email_to_users",
		"erpnext.quality_management.doctype.quality_review.quality_review.review",
		"erpnext.support.doctype.service_level_agreement.service_level_agreement.check_agreement_status",
		"erpnext.crm.doctype.email_campaign.email_campaign.send_email_to_leads_or_contacts",
		"erpnext.crm.doctype.email_campaign.email_campaign.set_email_campaign_status",
		"erpnext.selling.doctype.quotation.quotation.set_expired_status",
		"erpnext.buying.doctype.supplier_quotation.supplier_quotation.set_expired_status",
		"erpnext.accounts.doctype.process_statement_of_accounts.process_statement_of_accounts.send_auto_email",
		"erpnext.accounts.utils.auto_create_exchange_rate_revaluation_daily",
		"erpnext.accounts.utils.run_ledger_health_checks",
		"erpnext.assets.doctype.asset_maintenance_log.asset_maintenance_log.update_asset_maintenance_log_status",
		"erpnext.tbyt.expiry.update_document_status",
	],
	"weekly": [
		"erpnext.accounts.utils.auto_create_exchange_rate_revaluation_weekly",
	],
	"daily_long": [
		"erpnext.accounts.doctype.process_subscription.process_subscription.create_subscription_process",
		"erpnext.setup.doctype.email_digest.email_digest.send",
		"erpnext.manufacturing.doctype.bom_update_tool.bom_update_tool.auto_update_latest_price_in_all_boms",
		"erpnext.crm.utils.open_leads_opportunities_based_on_todays_event",
		"erpnext.assets.doctype.asset.depreciation.post_depreciation_entries",
	],
	"monthly_long": [
		"erpnext.accounts.deferred_revenue.process_deferred_accounting",
		"erpnext.accounts.utils.auto_create_exchange_rate_revaluation_monthly",
	],
}

email_brand_image = "assets/erpnext/images/miyano-logo.png"

default_mail_footer = """
	<span class="text-muted">Công ty TNHH Miyano Việt Nam</span>
"""

get_translated_dict = {("doctype", "Global Defaults"): "frappe.geo.country_info.get_translated_dict"}

bot_parsers = [
	"erpnext.utilities.bot.FindItemBot",
]


payment_gateway_enabled = "erpnext.accounts.utils.create_payment_gateway_account"

communication_doctypes = ["Customer", "Supplier"]

advance_payment_doctypes = ["Sales Order", "Purchase Order"]

invoice_doctypes = ["Sales Invoice", "Purchase Invoice"]

bank_reconciliation_doctypes = [
	"Payment Entry",
	"Journal Entry",
	"Purchase Invoice",
	"Sales Invoice",
]

accounting_dimension_doctypes = [
	"GL Entry",
	"Payment Ledger Entry",
	"Sales Invoice",
	"Purchase Invoice",
	"Payment Entry",
	"Asset",
	"Stock Entry",
	"Budget",
	"Delivery Note",
	"Sales Invoice Item",
	"Purchase Invoice Item",
	"Purchase Order Item",
	"Sales Order Item",
	"Journal Entry Account",
	"Material Request Item",
	"Delivery Note Item",
	"Purchase Receipt Item",
	"Stock Entry Detail",
	"Payment Entry Deduction",
	"Sales Taxes and Charges",
	"Purchase Taxes and Charges",
	"Shipping Rule",
	"Landed Cost Item",
	"Asset Value Adjustment",
	"Asset Repair",
	"Asset Capitalization",
	"Loyalty Program",
	"Stock Reconciliation",
	"POS Profile",
	"Opening Invoice Creation Tool",
	"Opening Invoice Creation Tool Item",
	"Subscription",
	"Subscription Plan",
	"POS Invoice",
	"POS Invoice Item",
	"Purchase Order",
	"Purchase Receipt",
	"Sales Order",
	"Subcontracting Order",
	"Subcontracting Order Item",
	"Subcontracting Receipt",
	"Subcontracting Receipt Item",
	"Account Closing Balance",
	"Supplier Quotation",
	"Supplier Quotation Item",
	"Payment Reconciliation",
	"Payment Reconciliation Allocation",
	"Payment Request",
	"Asset Movement Item",
	"Asset Depreciation Schedule",
]

get_matching_queries = (
	"erpnext.accounts.doctype.bank_reconciliation_tool.bank_reconciliation_tool.get_matching_queries"
)

get_amounts_not_reflected_in_system_for_bank_reconciliation_statement = "erpnext.accounts.report.bank_reconciliation_statement.bank_reconciliation_statement.get_amounts_not_reflected_in_system_for_bank_reconciliation_statement"

get_payment_entries_for_bank_clearance = (
	"erpnext.accounts.doctype.bank_clearance.bank_clearance.get_payment_entries_for_bank_clearance"
)

get_entries_for_bank_clearance_summary = "erpnext.accounts.report.bank_clearance_summary.bank_clearance_summary.get_entries_for_bank_clearance_summary"

get_entries_for_bank_reconciliation_statement = "erpnext.accounts.report.bank_reconciliation_statement.bank_reconciliation_statement.get_entries_for_bank_reconciliation_statement"

regional_overrides = {
	"France": {"erpnext.tests.test_regional.test_method": "erpnext.regional.france.utils.test_method"},
	"United Arab Emirates": {
		"erpnext.controllers.taxes_and_totals.update_itemised_tax_data": "erpnext.regional.united_arab_emirates.utils.update_itemised_tax_data",
		"erpnext.accounts.doctype.purchase_invoice.purchase_invoice.make_regional_gl_entries": "erpnext.regional.united_arab_emirates.utils.make_regional_gl_entries",
	},
	"Saudi Arabia": {
		"erpnext.controllers.taxes_and_totals.update_itemised_tax_data": "erpnext.regional.united_arab_emirates.utils.update_itemised_tax_data"
	},
	"Italy": {
		"erpnext.controllers.taxes_and_totals.update_itemised_tax_data": "erpnext.regional.italy.utils.update_itemised_tax_data",
		"erpnext.controllers.accounts_controller.validate_regional": "erpnext.regional.italy.utils.sales_invoice_validate",
	},
}
user_privacy_documents = [
	{
		"doctype": "Lead",
		"match_field": "email_id",
		"personal_fields": ["phone", "mobile_no", "fax", "website", "lead_name"],
	},
	{
		"doctype": "Opportunity",
		"match_field": "contact_email",
		"personal_fields": ["contact_mobile", "contact_display", "customer_name"],
	},
]

# ERPNext doctypes for Global Search
global_search_doctypes = {
	"Default": [
		{"doctype": "Customer", "index": 0},
		{"doctype": "Supplier", "index": 1},
		{"doctype": "Item", "index": 2},
		{"doctype": "Warehouse", "index": 3},
		{"doctype": "Account", "index": 4},
		{"doctype": "Employee", "index": 5},
		{"doctype": "BOM", "index": 6},
		{"doctype": "Sales Invoice", "index": 7},
		{"doctype": "Sales Order", "index": 8},
		{"doctype": "Quotation", "index": 9},
		{"doctype": "Work Order", "index": 10},
		{"doctype": "Purchase Order", "index": 11},
		{"doctype": "Purchase Receipt", "index": 12},
		{"doctype": "Purchase Invoice", "index": 13},
		{"doctype": "Delivery Note", "index": 14},
		{"doctype": "Stock Entry", "index": 15},
		{"doctype": "Material Request", "index": 16},
		{"doctype": "Delivery Trip", "index": 17},
		{"doctype": "Pick List", "index": 18},
		{"doctype": "Payment Entry", "index": 22},
		{"doctype": "Lead", "index": 23},
		{"doctype": "Opportunity", "index": 24},
		{"doctype": "Item Price", "index": 25},
		{"doctype": "Purchase Taxes and Charges Template", "index": 26},
		{"doctype": "Sales Taxes and Charges", "index": 27},
		{"doctype": "Asset", "index": 28},
		{"doctype": "Project", "index": 29},
		{"doctype": "Task", "index": 30},
		{"doctype": "Timesheet", "index": 31},
		{"doctype": "Issue", "index": 32},
		{"doctype": "Serial No", "index": 33},
		{"doctype": "Batch", "index": 34},
		{"doctype": "Branch", "index": 35},
		{"doctype": "Department", "index": 36},
		{"doctype": "Designation", "index": 38},
		{"doctype": "Maintenance Schedule", "index": 45},
		{"doctype": "Maintenance Visit", "index": 46},
		{"doctype": "Warranty Claim", "index": 47},
	],
}

additional_timeline_content = {"*": ["erpnext.telephony.doctype.call_log.call_log.get_linked_call_logs"]}


extend_bootinfo = [
	"erpnext.support.doctype.service_level_agreement.service_level_agreement.add_sla_doctypes",
	"erpnext.startup.boot.bootinfo",
	"erpnext.supply_notification.boot.bootinfo",
	# Logo navbar Desk: phải ở extend_bootinfo, boot_session chạy trước khi Frappe gán logo
	"erpnext.utilities.branding.set_desk_logo",
]


default_log_clearing_doctypes = {
	"Repost Item Valuation": 60,
}

export_python_type_annotations = True

fields_for_group_similar_items = ["qty", "amount"]
