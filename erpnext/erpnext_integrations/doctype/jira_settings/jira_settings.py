# Copyright (c) 2026, Miyano Vietnam and contributors
# For license information, please see license.txt

"""Kết nối ERP với Jira Cloud (REST API v3, Basic Auth email + API token).

Các tính năng Jira khác gọi `jira_request()` thay vì tự dựng HTTP request,
để mọi lời gọi dùng chung cấu hình, timeout và cách báo lỗi.
"""

import frappe
import requests
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

DOCTYPE = "Jira Settings"
TIMEOUT = 20  # giây

ERROR_MESSAGES = {
	400: "Jira từ chối dữ liệu gửi sang.",
	401: "Email hoặc API token không đúng, hoặc token đã hết hạn / bị thu hồi.",
	403: "Tài khoản không có quyền truy cập tài nguyên này trên Jira.",
	404: "Không tìm thấy trên Jira. Kiểm tra lại Jira Site URL.",
	429: "Jira đang giới hạn tần suất gọi (rate limit). Thử lại sau ít phút.",
}


class JiraError(frappe.ValidationError):
	pass


class JiraSettings(Document):
	def validate(self):
		if self.site_url:
			self.site_url = self.site_url.strip().rstrip("/")
			if not self.site_url.startswith("https://"):
				frappe.throw(_("Jira Site URL phải bắt đầu bằng https://"))
		if self.auth_email:
			self.auth_email = self.auth_email.strip()


def get_settings() -> JiraSettings:
	settings = frappe.get_cached_doc(DOCTYPE)
	if not settings.enabled:
		frappe.throw(_("Kết nối Jira chưa được bật trong Jira Settings."), JiraError)
	return settings


def jira_request(method: str, path: str, settings: JiraSettings | None = None, quiet: bool = False, **kwargs):
	"""Gọi Jira REST API, trả về JSON (dict/list) hoặc None nếu phản hồi rỗng.

	`path` là đường dẫn tương đối, ví dụ "/rest/api/3/myself".
	Lỗi HTTP / mạng được đổi thành JiraError với thông báo tiếng Việt; `quiet=True` thì
	chỉ raise (không hiện hộp thoại) để nơi gọi tự xử lý, ví dụ thử lại.
	"""
	settings = settings or get_settings()
	token = settings.get_password("api_token", raise_exception=False)
	if not (settings.site_url and settings.auth_email and token):
		_fail(_("Thiếu Jira Site URL, Account Email hoặc API Token."), quiet=quiet)

	headers = {"Accept": "application/json", **kwargs.pop("headers", {})}
	try:
		response = requests.request(
			method,
			settings.site_url + path,
			auth=(settings.auth_email, token),
			headers=headers,
			timeout=TIMEOUT,
			**kwargs,
		)
	except requests.Timeout:
		_fail(_("Hết thời gian chờ phản hồi từ Jira ({0} giây).").format(TIMEOUT), quiet=quiet)
	except requests.RequestException as e:
		_fail(_("Không kết nối được tới Jira: {0}").format(type(e).__name__), quiet=quiet)

	if not response.ok:
		message = _(ERROR_MESSAGES.get(response.status_code) or "Jira trả về lỗi HTTP {0}.").format(
			response.status_code
		)
		detail = _error_detail(response)
		if detail:
			message = f"{message} {detail}"
		_fail(message, response.status_code, quiet=quiet)

	return response.json() if response.content else None


def _error_detail(response) -> str:
	"""Gom errorMessages / errors trong body lỗi của Jira thành một dòng."""
	try:
		body = response.json()
	except ValueError:
		return ""
	if not isinstance(body, dict):
		return ""
	parts = [str(m) for m in body.get("errorMessages") or []]
	parts += [f"{field}: {msg}" for field, msg in (body.get("errors") or {}).items()]
	return "; ".join(parts)


def _fail(message: str, status_code: int | None = None, quiet: bool = False):
	if not quiet:
		frappe.throw(message, JiraError)
	exc = JiraError(message)
	exc.status_code = status_code
	raise exc


@frappe.whitelist()
def test_connection():
	"""Gọi /myself để xác nhận URL + email + token hợp lệ; ghi kết quả vào Jira Settings."""
	frappe.has_permission(DOCTYPE, "write", throw=True)
	settings = frappe.get_doc(DOCTYPE)

	try:
		me = jira_request("GET", "/rest/api/3/myself", settings=settings)
	except JiraError as e:
		_save_status(f"Lỗi: {e}", None)
		frappe.db.commit()  # giữ trạng thái lỗi dù request bị rollback
		raise

	connected_as = f"{me.get('displayName')} <{me.get('emailAddress') or settings.auth_email}>"
	_save_status("Đã kết nối", connected_as)
	return {"display_name": me.get("displayName"), "account_id": me.get("accountId")}


def _save_status(status: str, connected_as: str | None):
	frappe.db.set_single_value(
		DOCTYPE,
		{"connection_status": status[:140], "connected_as": connected_as, "last_tested": now_datetime()},
	)
	frappe.clear_document_cache(DOCTYPE, DOCTYPE)
