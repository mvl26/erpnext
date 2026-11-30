// Copyright (c) 2026, Miyano Vietnam and contributors
// For license information, please see license.txt

frappe.listview_settings["Jira Issue"] = {
	onload(listview) {
		if (!frappe.user.has_role(["System Manager", "Projects Manager"])) return;
		listview.page.add_inner_button(__("Đồng bộ từ Jira"), () => {
			frappe
				.call({
					method: "erpnext.erpnext_integrations.jira_sync.sync_now",
					freeze: true,
					freeze_message: __("Đang kéo issue từ Jira..."),
				})
				.then((r) => {
					const c = r.message || {};
					frappe.show_alert({
						message: __("Jira {0}: thêm {1}, cập nhật {2}, không đổi {3}", [
							c.projects,
							c.created,
							c.updated,
							c.unchanged,
						]),
						indicator: "green",
					});
					listview.refresh();
				});
		});
	},
};
