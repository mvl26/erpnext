frappe.provide("erpnext.projects");

frappe.ui.form.on("Task", {
	setup: function (frm) {
		frm.make_methods = {
			Timesheet: () =>
				frappe.model.open_mapped_doc({
					method: "erpnext.projects.doctype.task.task.make_timesheet",
					frm: frm,
				}),
		};
	},

	onload: function (frm) {
		frm.set_query("task", "depends_on", function () {
			let filters = {
				name: ["!=", frm.doc.name],
			};
			if (frm.doc.project) filters["project"] = frm.doc.project;
			return {
				filters: filters,
			};
		});

		frm.set_query("parent_task", function () {
			let filters = {
				is_group: 1,
				name: ["!=", frm.doc.name],
			};
			if (frm.doc.project) filters["project"] = frm.doc.project;
			return {
				filters: filters,
			};
		});
	},

	is_group: function (frm) {
		frappe.call({
			method: "erpnext.projects.doctype.task.task.check_if_child_exists",
			args: {
				name: frm.doc.name,
			},
			callback: function (r) {
				if (r.message.length > 0) {
					let message = __(
						"Cannot convert Task to non-group because the following child Tasks exist: {0}.",
						[r.message.join(", ")]
					);
					frappe.msgprint(message);
					frm.reload_doc();
				}
			},
		});
	},

	refresh: function (frm) {
		erpnext.projects.setup_jira_buttons(frm);
	},

	validate: function (frm) {
		frm.doc.project && frappe.model.remove_from_locals("Project", frm.doc.project);
	},
});

// Nút Jira: tạo issue (một chiều ERP → Jira), làm mới trạng thái, mở issue.
erpnext.projects.setup_jira_buttons = function (frm) {
	if (frm.is_new()) return;
	const JIRA = "erpnext.erpnext_integrations.jira_issue";
	const group = __("Jira");

	frappe.call({ method: `${JIRA}.get_jira_defaults` }).then((r) => {
		const defaults = r.message || {};
		if (!defaults.enabled) return;

		if (frm.doc.jira_issue_key) {
			frm.add_custom_button(
				__("Mở {0}", [frm.doc.jira_issue_key]),
				() => {
					window.open(frm.doc.jira_issue_url, "_blank");
				},
				group
			);
			if (!defaults.can_use) return;
			frm.add_custom_button(
				__("Làm mới trạng thái"),
				() => {
					frappe
						.call({
							method: `${JIRA}.refresh_jira_status`,
							args: { doctype: frm.doc.doctype, name: frm.doc.name },
							freeze: true,
						})
						.then((res) => {
							frappe.show_alert({
								message: __("Trạng thái Jira: {0}", [res.message.status]),
								indicator: "green",
							});
							frm.reload_doc();
						});
				},
				group
			);
			return;
		}

		if (!defaults.can_use || !frm.perm[0] || !frm.perm[0].write) return;
		frm.add_custom_button(
			__("Tạo issue Jira"),
			() => {
				const dialog = new frappe.ui.Dialog({
					title: __("Tạo issue Jira"),
					fields: [
						{
							fieldname: "project_key",
							fieldtype: "Data",
							label: __("Jira Project Key"),
							reqd: 1,
							default: frm.doc.jira_project_key || defaults.default_project_key,
						},
						{
							fieldtype: "HTML",
							options: `<p class="text-muted small">${__(
								"Chỉ gửi sang Jira: tiêu đề, mô tả, hạn kết thúc dự kiến và mức ưu tiên."
							)}</p>`,
						},
					],
					primary_action_label: __("Tạo"),
					primary_action(values) {
						dialog.hide();
						frappe
							.call({
								method: `${JIRA}.create_jira_issue`,
								args: {
									doctype: frm.doc.doctype,
									name: frm.doc.name,
									project_key: values.project_key,
								},
								freeze: true,
								freeze_message: __("Đang tạo issue trên Jira..."),
							})
							.then((res) => {
								const msg = res.message;
								frappe.show_alert({
									message: msg.reused
										? __("Đã gắn lại issue có sẵn {0}", [msg.key])
										: __("Đã tạo issue {0}", [msg.key]),
									indicator: "green",
								});
								frm.reload_doc();
							});
					},
				});
				dialog.show();
			},
			group
		);
	});
};
