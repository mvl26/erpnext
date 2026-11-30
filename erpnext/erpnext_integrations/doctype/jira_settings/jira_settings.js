// Copyright (c) 2026, Miyano Vietnam and contributors
// For license information, please see license.txt

frappe.ui.form.on("Jira Settings", {
	refresh(frm) {
		if (!frm.doc.enabled) return;
		frm.add_custom_button(__("Test Connection"), () => {
			if (frm.is_dirty()) {
				frappe.msgprint(__("Lưu cấu hình trước khi kiểm tra kết nối."));
				return;
			}
			frappe.call({
				method: "erpnext.erpnext_integrations.doctype.jira_settings.jira_settings.test_connection",
				freeze: true,
				freeze_message: __("Đang kết nối tới Jira..."),
				callback(r) {
					frappe.show_alert({
						message: __("Đã kết nối Jira với tài khoản {0}", [r.message.display_name]),
						indicator: "green",
					});
					frm.reload_doc();
				},
				error() {
					frm.reload_doc();
				},
			});
		});
	},
});
