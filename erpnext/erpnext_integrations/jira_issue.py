# Copyright (c) 2026, Miyano Vietnam and contributors
# For license information, please see license.txt

"""Tạo issue Jira từ chứng từ ERP và kéo trạng thái issue về (một chiều ERP → Jira).

Chứng từ hỗ trợ khai trong SOURCES. Mỗi chứng từ cần các field:
jira_project_key, jira_issue_key, jira_issue_url, jira_status, jira_last_synced.

Chống tạo trùng:
1. Chứng từ đã có jira_issue_key → từ chối.
2. Khóa dòng chứng từ (SELECT ... FOR UPDATE) trong lúc gọi Jira.
3. Mỗi issue mang nhãn erp-<doctype>-<name>; trước khi tạo, tìm theo nhãn — lần trước
   timeout nhưng Jira đã tạo thì gắn lại issue cũ thay vì tạo mới.
"""

import re
from html import unescape

import frappe
from frappe import _
from frappe.utils import cstr, getdate, now_datetime

from erpnext.erpnext_integrations.doctype.jira_settings.jira_settings import (
	JiraError,
	get_settings,
	jira_request,
)

SUMMARY_MAX = 255
SEARCH_BATCH = 50

# Vai trò được tạo issue / làm mới trạng thái (Jira Manager cấu hình, cũng được dùng)
JIRA_USER_ROLES = ("Jira User", "Jira Manager")

# Mức ưu tiên ERP → tên priority mặc định của Jira Cloud
PRIORITY_MAP = {"Low": "Low", "Medium": "Medium", "High": "High", "Urgent": "Highest"}


def _task_payload(doc) -> dict:
	return {
		"summary": doc.subject,
		"description": doc.description,
		"duedate": doc.exp_end_date,
		"priority": doc.priority,
	}


def _hd_ticket_payload(doc) -> dict:
	# không gửi người gửi (raised_by), khách hàng hay hội thoại — chỉ nội dung yêu cầu
	return {
		"summary": doc.subject,
		"description": doc.description,
		"duedate": doc.get("resolution_by"),
		"priority": doc.priority,
	}


# doctype → (hàm lấy dữ liệu gửi sang Jira, các trạng thái ERP không cần đồng bộ nữa)
# Chỉ các trường trong payload được gửi đi — không gửi giá, chi phí hay dữ liệu nội bộ khác.
SOURCES = {
	"Task": (_task_payload, ("Completed", "Cancelled", "Template")),
	"HD Ticket": (_hd_ticket_payload, ("Resolved", "Closed")),
}


@frappe.whitelist()
def get_jira_defaults():
	"""Cho form biết có hiện nút Jira không. Không trả thông tin xác thực."""
	return {
		"enabled": bool(frappe.db.get_single_value("Jira Settings", "enabled")),
		"can_use": can_use_jira(),
		"default_project_key": frappe.db.get_single_value("Jira Settings", "default_project_key"),
	}


def can_use_jira(user: str | None = None) -> bool:
	return bool(set(frappe.get_roles(user)) & set(JIRA_USER_ROLES))


@frappe.whitelist()
def create_jira_issue(doctype: str, name: str, project_key: str | None = None):
	frappe.only_for(JIRA_USER_ROLES)
	_check_source(doctype)
	doc = frappe.get_doc(doctype, name)
	doc.check_permission("write")
	settings = get_settings()

	# khóa dòng để hai lần bấm cùng lúc không cùng tạo issue
	existing_key = frappe.db.get_value(doctype, name, "jira_issue_key", for_update=True)
	if existing_key:
		frappe.throw(_("{0} {1} đã có issue Jira {2}.").format(_(doctype), name, existing_key))

	project_key = cstr(project_key or doc.get("jira_project_key") or settings.default_project_key)
	project_key = project_key.strip().upper()
	if not project_key:
		frappe.throw(
			_("Chưa chọn Jira Project Key (nhập trên chứng từ hoặc đặt mặc định trong Jira Settings).")
		)

	label = make_label(doctype, name)
	found = _find_by_label(label, settings)
	if found:
		_link(doc, found["key"], _status_name(found), settings, project_key, created=False)
		return {"key": found["key"], "url": issue_url(settings, found["key"]), "reused": True}

	fields = build_fields(doc, project_key, settings.default_issue_type or "Task", label)
	issue = _create(fields, settings)
	status = _fetch_status(issue["key"], settings)
	_link(doc, issue["key"], status, settings, project_key, created=True)
	return {"key": issue["key"], "url": issue_url(settings, issue["key"]), "reused": False}


@frappe.whitelist()
def refresh_jira_status(doctype: str, name: str):
	frappe.only_for(JIRA_USER_ROLES)
	_check_source(doctype)
	doc = frappe.get_doc(doctype, name)
	doc.check_permission("read")
	if not doc.get("jira_issue_key"):
		frappe.throw(_("Chứng từ chưa có issue Jira."))

	settings = get_settings()
	data = jira_request("GET", f"/rest/api/3/issue/{doc.jira_issue_key}?fields=status", settings=settings)
	status = _status_name(data)
	doc.db_set({"jira_status": status, "jira_last_synced": now_datetime()}, update_modified=False)
	return {"status": status}


def sync_jira_statuses():
	"""Job định kỳ: cập nhật trạng thái mọi issue đang mở, gom theo lô để tránh rate limit."""
	if not frappe.db.get_single_value("Jira Settings", "enabled"):
		return
	settings = get_settings()

	for doctype, (_payload, done_statuses) in SOURCES.items():
		# HD Ticket chỉ có khi cài helpdesk (field Jira do jira_helpdesk dựng)
		if not frappe.db.exists("DocType", doctype) or not frappe.db.has_column(doctype, "jira_issue_key"):
			continue
		rows = frappe.get_all(
			doctype,
			filters={"jira_issue_key": ["is", "set"], "status": ["not in", done_statuses]},
			fields=["name", "jira_issue_key"],
			limit=1000,
		)
		for start in range(0, len(rows), SEARCH_BATCH):
			batch = rows[start : start + SEARCH_BATCH]
			try:
				statuses = _fetch_statuses([r.jira_issue_key for r in batch], settings)
			except JiraError:
				frappe.log_error(title=f"Jira status sync failed ({doctype})")
				continue
			now = now_datetime()
			for row in batch:
				if row.jira_issue_key in statuses:
					frappe.db.set_value(
						doctype,
						row.name,
						{"jira_status": statuses[row.jira_issue_key], "jira_last_synced": now},
						update_modified=False,
					)
		frappe.db.commit()


# ---------------------------------------------------------------------------
# helpers


def make_label(doctype: str, name: str) -> str:
	"""Nhãn Jira không được có khoảng trắng."""
	return re.sub(r"[^a-z0-9_-]+", "-", f"erp-{doctype}-{name}".lower()).strip("-")


def issue_url(settings, key: str) -> str:
	return f"{settings.site_url}/browse/{key}"


def build_fields(doc, project_key: str, issue_type: str, label: str) -> dict:
	data = SOURCES[doc.doctype][0](doc)
	fields = {
		"project": {"key": project_key},
		"issuetype": {"name": issue_type},
		"summary": cstr(data.get("summary")).strip()[:SUMMARY_MAX] or doc.name,
		"description": to_adf(data.get("description"), footer=f"Tạo từ ERP Miyano: {doc.doctype} {doc.name}"),
		"labels": [label],
	}
	if data.get("duedate"):
		fields["duedate"] = str(getdate(data["duedate"]))
	if PRIORITY_MAP.get(data.get("priority")):
		fields["priority"] = {"name": PRIORITY_MAP[data["priority"]]}
	return fields


def to_adf(html: str | None, footer: str | None = None) -> dict:
	"""Đổi HTML của Text Editor sang Atlassian Document Format (đoạn văn thuần)."""
	text = _html_to_text(html)
	lines = [line.strip() for line in text.splitlines() if line.strip()]
	if footer:
		lines.append(footer)
	return {
		"type": "doc",
		"version": 1,
		"content": [{"type": "paragraph", "content": [{"type": "text", "text": line}]} for line in lines],
	}


def _html_to_text(html: str | None) -> str:
	if not html:
		return ""
	html = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>|</h[1-6]>", "\n", html)
	html = re.sub(r"<[^>]+>", "", html)
	return unescape(html)


def _check_source(doctype: str):
	if doctype not in SOURCES:
		frappe.throw(_("Chưa hỗ trợ tạo issue Jira cho {0}.").format(_(doctype)))


def _create(fields: dict, settings) -> dict:
	try:
		return jira_request(
			"POST", "/rest/api/3/issue", settings=settings, quiet=True, json={"fields": fields}
		)
	except JiraError as e:
		# project không bật trường priority trên màn hình tạo → bỏ priority rồi thử lại một lần
		if getattr(e, "status_code", None) == 400 and "priority" in str(e).lower() and "priority" in fields:
			fields = {k: v for k, v in fields.items() if k != "priority"}
			return jira_request("POST", "/rest/api/3/issue", settings=settings, json={"fields": fields})
		frappe.log_error(title="Jira create issue failed")
		frappe.throw(str(e), JiraError)


def _find_by_label(label: str, settings) -> dict | None:
	data = jira_request(
		"GET",
		"/rest/api/3/search/jql",
		settings=settings,
		params={"jql": f'labels = "{label}" ORDER BY created ASC', "fields": "status", "maxResults": 1},
	)
	issues = (data or {}).get("issues") or []
	return issues[0] if issues else None


def _fetch_status(key: str, settings) -> str:
	try:
		data = jira_request("GET", f"/rest/api/3/issue/{key}?fields=status", settings=settings, quiet=True)
	except JiraError:
		return ""
	return _status_name(data)


def _fetch_statuses(keys: list[str], settings) -> dict[str, str]:
	try:
		data = jira_request(
			"GET",
			"/rest/api/3/search/jql",
			settings=settings,
			quiet=True,
			params={"jql": f"key in ({','.join(keys)})", "fields": "status", "maxResults": len(keys)},
		)
		return {i["key"]: _status_name(i) for i in (data or {}).get("issues") or []}
	except JiraError:
		# một key đã bị xóa trên Jira làm hỏng cả câu JQL → lấy từng issue
		result = {}
		for key in keys:
			status = _fetch_status(key, settings)
			if status:
				result[key] = status
		return result


def _status_name(issue: dict | None) -> str:
	return (((issue or {}).get("fields") or {}).get("status") or {}).get("name") or ""


def _link(doc, key: str, status: str, settings, project_key: str, created: bool):
	doc.db_set(
		{
			"jira_project_key": project_key,
			"jira_issue_key": key,
			"jira_issue_url": issue_url(settings, key),
			"jira_status": status,
			"jira_last_synced": now_datetime(),
		},
		update_modified=False,
	)
	action = _("Đã tạo issue Jira") if created else _("Đã gắn lại issue Jira có sẵn")
	doc.add_comment("Info", f"{action} {key} ({frappe.session.user})")
