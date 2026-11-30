# Copyright (c) 2026, Miyano Vietnam and contributors
# For license information, please see license.txt

"""Nút Jira trên HD Ticket (app helpdesk).

HD Ticket thuộc app helpdesk nên không sửa schema của nó: các field Jira là Custom
Field, nút trên giao diện agent (/helpdesk, Vue) là một HD Form Script. Cả hai dựng
lại mỗi lần migrate (chạy được nhiều lần); site không cài helpdesk thì bỏ qua.
"""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

DOCTYPE = "HD Ticket"
FORM_SCRIPT_NAME = "Miyano Jira Actions"

CUSTOM_FIELDS = {
	DOCTYPE: [
		{
			"fieldname": "jira_section",
			"fieldtype": "Section Break",
			"label": "Jira",
			"insert_after": "feedback_extra",
			"collapsible": 1,
		},
		{
			"fieldname": "jira_project_key",
			"fieldtype": "Data",
			"label": "Jira Project Key",
			"insert_after": "jira_section",
			"no_copy": 1,
		},
		{
			"fieldname": "jira_issue_key",
			"fieldtype": "Data",
			"label": "Jira Issue",
			"insert_after": "jira_project_key",
			"read_only": 1,
			"no_copy": 1,
			"search_index": 1,
		},
		{
			"fieldname": "jira_issue_url",
			"fieldtype": "Data",
			"label": "Jira Link",
			"options": "URL",
			"insert_after": "jira_issue_key",
			"read_only": 1,
			"no_copy": 1,
		},
		{
			"fieldname": "jira_column_break",
			"fieldtype": "Column Break",
			"insert_after": "jira_issue_url",
		},
		{
			"fieldname": "jira_status",
			"fieldtype": "Data",
			"label": "Jira Status",
			"insert_after": "jira_column_break",
			"read_only": 1,
			"no_copy": 1,
		},
		{
			"fieldname": "jira_last_synced",
			"fieldtype": "Datetime",
			"label": "Jira Last Synced",
			"insert_after": "jira_status",
			"read_only": 1,
			"no_copy": 1,
		},
	]
}

# Chạy trong trình duyệt của agent (helpdesk gọi setupForm với doc, call, createToast...).
FORM_SCRIPT = """\
// Do Miyano ERP dựng (erpnext/erpnext_integrations/jira_helpdesk.py). Sửa ở đó, không sửa ở đây:
// mỗi lần migrate nội dung này được ghi lại.
async function setupForm({ doc, call, createToast }) {
	const M = "erpnext.erpnext_integrations.jira_issue";
	if (!doc || !doc.name) return { actions: [] };

	let defaults = {};
	try {
		defaults = (await call(M + ".get_jira_defaults")) || {};
	} catch (e) {
		return { actions: [] };
	}
	if (!defaults.enabled) return { actions: [] };

	const showError = (e) =>
		createToast({
			message: (e && e.messages && e.messages[0]) || (e && e.message) || "Lỗi khi gọi Jira",
			type: "error",
		});

	if (doc.jira_issue_key) {
		const open = {
			label: "Jira " + doc.jira_issue_key + (doc.jira_status ? " · " + doc.jira_status : ""),
			onClick: () => window.open(doc.jira_issue_url, "_blank"),
		};
		if (!defaults.can_use) return { actions: [open] };
		return {
			actions: [
				open,
				{
					label: "Làm mới Jira",
					onClick: async () => {
						try {
							const r = await call(M + ".refresh_jira_status", { doctype: "HD Ticket", name: doc.name });
							createToast({ message: "Trạng thái Jira: " + r.status, type: "success" });
							setTimeout(() => window.location.reload(), 800);
						} catch (e) {
							showError(e);
						}
					},
				},
			],
		};
	}

	// chỉ Jira User / Jira Manager được đẩy dữ liệu sang Jira
	if (!defaults.can_use) return { actions: [] };

	return {
		actions: [
			{
				label: "Tạo issue Jira",
				onClick: async () => {
					const project = doc.jira_project_key || defaults.default_project_key || "";
					const ok = window.confirm(
						"Tạo issue Jira cho ticket #" + doc.name + " trong project " + (project || "(chưa đặt)") + "?\\n" +
						"Chỉ gửi sang Jira: tiêu đề, mô tả, hạn xử lý, mức ưu tiên."
					);
					if (!ok) return;
					try {
						const r = await call(M + ".create_jira_issue", { doctype: "HD Ticket", name: doc.name });
						createToast({
							message: (r.reused ? "Đã gắn lại issue có sẵn " : "Đã tạo issue ") + r.key,
							type: "success",
						});
						setTimeout(() => window.location.reload(), 800);
					} catch (e) {
						showError(e);
					}
				},
			},
		],
	};
}
"""


def after_migrate():
	if not frappe.db.exists("DocType", DOCTYPE):
		return
	create_custom_fields(CUSTOM_FIELDS, update=True)
	_ensure_form_script()


def _ensure_form_script():
	"""Ghi lại nội dung script; giữ nguyên trạng thái Enabled người dùng đã đặt."""
	if frappe.db.exists("HD Form Script", FORM_SCRIPT_NAME):
		frappe.db.set_value("HD Form Script", FORM_SCRIPT_NAME, "script", FORM_SCRIPT)
		return
	frappe.get_doc(
		{
			"doctype": "HD Form Script",
			"name": FORM_SCRIPT_NAME,
			"dt": DOCTYPE,
			"apply_to": "Form",
			"enabled": 1,
			"script": FORM_SCRIPT,
		}
	).insert(ignore_permissions=True, set_name=FORM_SCRIPT_NAME)
