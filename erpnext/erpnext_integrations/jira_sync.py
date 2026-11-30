# Copyright (c) 2026, Miyano Vietnam and contributors
# For license information, please see license.txt

"""Kéo issue từ Jira về ERP, lưu vào DocType "Jira Issue" (chiều Jira → ERP, chỉ đọc).

- Project cần kéo: Jira Settings → Sync Project Keys (để trống thì dùng Default Project Key).
- Lần đầu kéo toàn bộ issue của các project; các lần sau chỉ kéo issue vừa tạo/sửa kể từ
  lần trước (thêm 10 phút dư cho lệch giờ).
- Issue đã có thì cập nhật, chưa có thì tạo. Không xóa bản ghi khi issue bị xóa trên Jira.
- Issue do ERP tạo (Task / HD Ticket có jira_issue_key) được gắn ngược về chứng từ đó và
  cập nhật luôn trạng thái trên chứng từ.
"""

import re
from datetime import datetime, timezone

import frappe
from frappe import _
from frappe.utils import cstr, get_datetime, now_datetime
from frappe.utils.data import convert_utc_to_system_timezone

from erpnext.erpnext_integrations.doctype.jira_settings.jira_settings import get_settings, jira_request
from erpnext.erpnext_integrations.jira_issue import SOURCES, issue_url

DOCTYPE = "Jira Issue"
PAGE_SIZE = 100
MAX_PAGES = 50  # tối đa 5.000 issue mỗi lần chạy; phần còn lại lấy ở lần sau
MARGIN_MINUTES = 10
FIELDS = (
	"summary,status,issuetype,priority,assignee,reporter,duedate,created,updated,labels,description,project"
)


def sync_jira_issues():
	"""Job định kỳ (hooks.py). Lỗi ghi Error Log, không làm hỏng các job khác."""
	if not frappe.db.get_single_value("Jira Settings", "enabled"):
		return
	if not project_keys(frappe.get_cached_doc("Jira Settings")):
		return
	try:
		pull_issues()
	except Exception:
		frappe.log_error(title="Jira issue sync failed")


@frappe.whitelist()
def sync_now():
	frappe.only_for(("System Manager", "Projects Manager"))
	return pull_issues()


def project_keys(settings) -> list[str]:
	raw = settings.get("sync_project_keys") or settings.get("default_project_key") or ""
	keys = [k.strip().upper() for k in re.split(r"[,;\n]+", raw) if k.strip()]
	# key project Jira chỉ gồm chữ, số, gạch dưới — mục nào khác bị bỏ cả mục (chặn chèn JQL)
	return [k for k in keys if re.fullmatch(r"[A-Z][A-Z0-9_]*", k)]


def build_jql(keys: list[str], last_sync, now) -> str:
	jql = f"project in ({','.join(keys)})"
	if last_sync:
		minutes = int((now - get_datetime(last_sync)).total_seconds() // 60) + MARGIN_MINUTES
		jql += f' AND updated >= "-{minutes}m"'
	return jql + " ORDER BY updated ASC"


def pull_issues(settings=None) -> dict:
	settings = settings or get_settings()
	keys = project_keys(settings)
	if not keys:
		frappe.throw(_("Chưa khai báo project cần đồng bộ (Sync Project Keys hoặc Default Project Key)."))

	started = now_datetime()
	jql = build_jql(keys, settings.get("last_issue_sync"), started)
	counts = {"created": 0, "updated": 0, "unchanged": 0}

	token = None
	for _page in range(MAX_PAGES):
		params = {"jql": jql, "fields": FIELDS, "maxResults": PAGE_SIZE}
		if token:
			params["nextPageToken"] = token
		data = jira_request("GET", "/rest/api/3/search/jql", settings=settings, params=params) or {}
		for issue in data.get("issues") or []:
			counts[upsert_issue(issue, settings)] += 1
		token = data.get("nextPageToken")
		if not token or data.get("isLast"):
			break

	frappe.db.set_single_value("Jira Settings", "last_issue_sync", started)
	frappe.clear_document_cache("Jira Settings", "Jira Settings")
	counts["projects"] = ", ".join(keys)
	return counts


def upsert_issue(issue: dict, settings) -> str:
	"""Tạo hoặc cập nhật một Jira Issue. Trả về 'created' / 'updated' / 'unchanged'."""
	key = issue["key"]
	values = issue_values(issue, settings)
	reference = _find_reference(key)
	if reference:
		values["reference_doctype"], values["reference_name"] = reference
		_update_reference_status(reference, values["status"])

	if not frappe.db.exists(DOCTYPE, key):
		frappe.get_doc({"doctype": DOCTYPE, "issue_key": key, **values}).insert(ignore_permissions=True)
		return "created"

	doc = frappe.get_doc(DOCTYPE, key)
	if (
		doc.jira_updated
		and values["jira_updated"]
		and get_datetime(doc.jira_updated) == values["jira_updated"]
	):
		frappe.db.set_value(DOCTYPE, key, "last_synced", values["last_synced"], update_modified=False)
		return "unchanged"
	doc.update(values)
	doc.save(ignore_permissions=True)
	return "updated"


def issue_values(issue: dict, settings) -> dict:
	f = issue.get("fields") or {}
	return {
		"summary": cstr(f.get("summary"))[:255],
		"project_key": (f.get("project") or {}).get("key") or issue["key"].split("-")[0],
		"issue_type": (f.get("issuetype") or {}).get("name"),
		"status": (f.get("status") or {}).get("name"),
		"priority": (f.get("priority") or {}).get("name"),
		"assignee": (f.get("assignee") or {}).get("displayName"),
		"reporter": (f.get("reporter") or {}).get("displayName"),
		"due_date": f.get("duedate"),
		"jira_created": parse_jira_datetime(f.get("created")),
		"jira_updated": parse_jira_datetime(f.get("updated")),
		"description": adf_to_text(f.get("description")),
		"labels": ", ".join(f.get("labels") or []),
		"issue_url": issue_url(settings, issue["key"]),
		"last_synced": now_datetime(),
	}


def parse_jira_datetime(value: str | None):
	"""'2026-11-30T16:12:00.123+0700' → datetime (không tz) theo múi giờ hệ thống ERP."""
	if not value:
		return None
	try:
		dt = datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%f%z")
	except ValueError:
		dt = datetime.fromisoformat(value)
	if dt.tzinfo is None:
		return dt
	utc = dt.astimezone(timezone.utc).replace(tzinfo=None)
	return convert_utc_to_system_timezone(utc).replace(tzinfo=None, microsecond=0)


def adf_to_text(node) -> str:
	"""Atlassian Document Format → văn bản thuần (giữ xuống dòng giữa các đoạn)."""
	if not node:
		return ""
	if isinstance(node, str):
		return node
	out: list[str] = []

	def walk(n: dict):
		kind = n.get("type")
		if kind == "text":
			out.append(n.get("text", ""))
		elif kind == "hardBreak":
			out.append("\n")
		elif kind in ("mention", "emoji"):
			out.append((n.get("attrs") or {}).get("text", ""))
		for child in n.get("content") or []:
			walk(child)
		if kind in ("paragraph", "heading", "listItem", "codeBlock", "blockquote", "tableRow"):
			out.append("\n")

	walk(node)
	return re.sub(r"\n{3,}", "\n\n", "".join(out)).strip()


def _find_reference(key: str):
	for doctype in SOURCES:
		if not frappe.db.exists("DocType", doctype) or not frappe.db.has_column(doctype, "jira_issue_key"):
			continue
		name = frappe.db.get_value(doctype, {"jira_issue_key": key})
		if name:
			return doctype, name
	return None


def _update_reference_status(reference, status: str | None):
	doctype, name = reference
	frappe.db.set_value(
		doctype,
		name,
		{"jira_status": status, "jira_last_synced": now_datetime()},
		update_modified=False,
	)
