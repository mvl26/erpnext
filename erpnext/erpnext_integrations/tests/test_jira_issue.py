# Copyright (c) 2026, Miyano Vietnam and contributors
# For license information, please see license.txt

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from erpnext.erpnext_integrations import jira_issue
from erpnext.erpnext_integrations.doctype.jira_settings.jira_settings import JiraError

JIRA_REQUEST = "erpnext.erpnext_integrations.jira_issue.jira_request"


class FakeJira:
	"""Giả lập Jira: ghi lại các lời gọi, trả kết quả theo path."""

	def __init__(self, found=None, reject_priority=False):
		self.found = found or []
		self.reject_priority = reject_priority
		self.created = []

	def __call__(self, method, path, settings=None, quiet=False, **kwargs):
		if path == "/rest/api/3/search/jql":
			return {"issues": self.found}
		if method == "POST" and path == "/rest/api/3/issue":
			fields = kwargs["json"]["fields"]
			if self.reject_priority and "priority" in fields:
				exc = JiraError("Jira từ chối dữ liệu gửi sang. priority: Field 'priority' cannot be set.")
				exc.status_code = 400
				raise exc
			self.created.append(fields)
			return {"key": f"TEST-{len(self.created)}"}
		if path.startswith("/rest/api/3/issue/"):
			return {"fields": {"status": {"name": "To Do"}}}
		raise AssertionError(f"unexpected call {method} {path}")


class TestJiraIssue(FrappeTestCase):
	def setUp(self):
		settings = frappe.get_doc("Jira Settings")
		settings.update(
			{
				"enabled": 1,
				"site_url": "https://example.atlassian.net",
				"auth_email": "bot@example.com",
				"api_token": "test-token",
				"default_project_key": "TEST",
				"default_issue_type": "Task",
			}
		)
		settings.save()
		self.task = frappe.get_doc(
			{
				"doctype": "Task",
				"subject": "Kiểm tra máy rửa tay",
				"description": "<p>Dòng 1</p><p>Dòng 2 &amp; 3</p>",
				"priority": "Urgent",
				"exp_end_date": "2026-12-31",
			}
		).insert()

	def test_label_has_no_spaces(self):
		self.assertEqual(jira_issue.make_label("HD Ticket", "123"), "erp-hd-ticket-123")

	def test_adf_from_html(self):
		adf = jira_issue.to_adf("<p>Dòng 1</p><p>Dòng 2 &amp; 3</p>", footer="cuối")
		texts = [p["content"][0]["text"] for p in adf["content"]]
		self.assertEqual(texts, ["Dòng 1", "Dòng 2 & 3", "cuối"])

	def test_fields_only_whitelisted(self):
		fields = jira_issue.build_fields(self.task, "TEST", "Task", "lbl")
		self.assertEqual(
			set(fields), {"project", "issuetype", "summary", "description", "labels", "duedate", "priority"}
		)
		self.assertEqual(fields["priority"], {"name": "Highest"})
		self.assertEqual(fields["duedate"], "2026-12-31")

	def test_create_links_issue_to_task(self):
		fake = FakeJira()
		with patch(JIRA_REQUEST, side_effect=fake):
			result = jira_issue.create_jira_issue("Task", self.task.name)
		self.assertEqual(result["key"], "TEST-1")
		self.assertFalse(result["reused"])
		self.task.reload()
		self.assertEqual(self.task.jira_issue_key, "TEST-1")
		self.assertEqual(self.task.jira_issue_url, "https://example.atlassian.net/browse/TEST-1")
		self.assertEqual(self.task.jira_status, "To Do")
		self.assertEqual(fake.created[0]["project"], {"key": "TEST"})

	def test_second_create_is_refused(self):
		fake = FakeJira()
		with patch(JIRA_REQUEST, side_effect=fake):
			jira_issue.create_jira_issue("Task", self.task.name)
			self.assertRaises(frappe.ValidationError, jira_issue.create_jira_issue, "Task", self.task.name)
		self.assertEqual(len(fake.created), 1)

	def test_existing_issue_with_label_is_reused(self):
		fake = FakeJira(found=[{"key": "TEST-9", "fields": {"status": {"name": "In Progress"}}}])
		with patch(JIRA_REQUEST, side_effect=fake):
			result = jira_issue.create_jira_issue("Task", self.task.name)
		self.assertTrue(result["reused"])
		self.assertEqual(fake.created, [])
		self.task.reload()
		self.assertEqual(self.task.jira_issue_key, "TEST-9")

	def test_priority_rejected_is_retried_without_it(self):
		fake = FakeJira(reject_priority=True)
		with patch(JIRA_REQUEST, side_effect=fake):
			jira_issue.create_jira_issue("Task", self.task.name)
		self.assertNotIn("priority", fake.created[0])

	def test_refresh_status(self):
		self.task.db_set("jira_issue_key", "TEST-1")
		with patch(JIRA_REQUEST, side_effect=FakeJira()):
			result = jira_issue.refresh_jira_status("Task", self.task.name)
		self.assertEqual(result["status"], "To Do")

	def test_user_without_jira_role_is_refused(self):
		user = "jira-no-role@example.com"
		if not frappe.db.exists("User", user):
			frappe.get_doc(
				{"doctype": "User", "email": user, "first_name": "No Role", "send_welcome_email": 0}
			).insert(ignore_permissions=True)
		frappe.set_user(user)
		try:
			self.assertFalse(jira_issue.get_jira_defaults()["can_use"])
			with patch(JIRA_REQUEST, side_effect=FakeJira()) as fake:
				self.assertRaises(
					frappe.PermissionError, jira_issue.create_jira_issue, "Task", self.task.name
				)
			fake.assert_not_called()
		finally:
			frappe.set_user("Administrator")
