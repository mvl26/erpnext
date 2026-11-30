# Copyright (c) 2026, Miyano Vietnam and contributors
# For license information, please see license.txt

"""Tạo vai trò Jira Manager / Jira User — không phụ thuộc ma trận RBAC.

Ma trận RBAC (erpnext/access) cũng khai hai vai trò này, nhưng chỉ chạy khi site bật
`mvl_rbac_enabled`. Site tắt RBAC thì quyền lấy từ JSON của DocType / Workspace, và
các dòng quyền đó trỏ tới hai vai trò này, nên vai trò phải có TRƯỚC khi migrate đồng bộ
DocType (before_migrate) — gọi lại ở after_migrate cho site mới cài.
"""

import frappe

JIRA_ROLES = ("Jira Manager", "Jira User")


def ensure_roles():
	if not frappe.db.table_exists("Role"):
		return
	for role in JIRA_ROLES:
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1, "is_custom": 1}).insert(
				ignore_permissions=True
			)
