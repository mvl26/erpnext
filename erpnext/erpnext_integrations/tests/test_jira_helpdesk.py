# Copyright (c) 2026, Miyano Vietnam and contributors
# For license information, please see license.txt

import unittest
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from erpnext.erpnext_integrations import jira_helpdesk, jira_issue
from erpnext.erpnext_integrations.tests.test_jira_issue import JIRA_REQUEST, FakeJira


class TestJiraHelpdesk(FrappeTestCase):
	def setUp(self):
		if not frappe.db.exists("DocType", "HD Ticket"):
			raise unittest.SkipTest("helpdesk chưa cài trên site")
		jira_helpdesk.after_migrate()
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

	def test_after_migrate_is_idempotent(self):
		jira_helpdesk.after_migrate()
		self.assertTrue(frappe.db.has_column("HD Ticket", "jira_issue_key"))
		self.assertEqual(frappe.db.count("HD Form Script", {"name": jira_helpdesk.FORM_SCRIPT_NAME}), 1)
		script = frappe.db.get_value("HD Form Script", jira_helpdesk.FORM_SCRIPT_NAME, "script")
		self.assertIn("function setupForm", script)

	def test_create_issue_from_ticket(self):
		ticket = frappe.get_doc(
			{
				"doctype": "HD Ticket",
				"subject": "Máy rửa tay báo lỗi cảm biến",
				"description": "<p>Khách báo cảm biến không nhận tay.</p>",
				"raised_by": "khach@example.com",
			}
		).insert(ignore_permissions=True)

		fake = FakeJira()
		with patch(JIRA_REQUEST, side_effect=fake):
			result = jira_issue.create_jira_issue("HD Ticket", ticket.name)

		self.assertEqual(result["key"], "TEST-1")
		sent = fake.created[0]
		self.assertEqual(sent["summary"], "Máy rửa tay báo lỗi cảm biến")
		self.assertNotIn("khach@example.com", frappe.as_json(sent))
		ticket.reload()
		self.assertEqual(ticket.jira_issue_key, "TEST-1")
