# Copyright (c) 2026, Miyano Vietnam and contributors
# For license information, please see license.txt

from unittest.mock import MagicMock, patch

import frappe
import requests
from frappe.tests.utils import FrappeTestCase

from erpnext.erpnext_integrations.doctype.jira_settings.jira_settings import (
	JiraError,
	jira_request,
)
from erpnext.erpnext_integrations.doctype.jira_settings.jira_settings import (
	test_connection as run_test_connection,
)

REQUEST = "erpnext.erpnext_integrations.doctype.jira_settings.jira_settings.requests.request"


def fake_response(status=200, payload=None):
	response = MagicMock()
	response.status_code = status
	response.ok = 200 <= status < 300
	response.content = b"{}" if payload is not None else b""
	response.json.return_value = payload
	return response


class TestJiraSettings(FrappeTestCase):
	def setUp(self):
		settings = frappe.get_doc("Jira Settings")
		settings.update(
			{
				"enabled": 1,
				"site_url": "https://example.atlassian.net/",
				"auth_email": "bot@example.com",
				"api_token": "test-token",
			}
		)
		settings.save()

	def test_site_url_is_normalised(self):
		self.assertEqual(
			frappe.db.get_single_value("Jira Settings", "site_url"), "https://example.atlassian.net"
		)

	def test_rejects_non_https_url(self):
		settings = frappe.get_doc("Jira Settings")
		settings.site_url = "http://example.atlassian.net"
		self.assertRaises(frappe.ValidationError, settings.save)

	def test_request_uses_basic_auth_and_returns_json(self):
		with patch(REQUEST, return_value=fake_response(payload={"ok": True})) as req:
			self.assertEqual(jira_request("GET", "/rest/api/3/myself"), {"ok": True})
		_, kwargs = req.call_args
		self.assertEqual(req.call_args.args[1], "https://example.atlassian.net/rest/api/3/myself")
		self.assertEqual(kwargs["auth"], ("bot@example.com", "test-token"))
		self.assertIn("timeout", kwargs)

	def test_http_errors_become_jira_error(self):
		for status in (401, 403, 404, 500):
			with patch(REQUEST, return_value=fake_response(status=status)):
				self.assertRaises(JiraError, jira_request, "GET", "/rest/api/3/myself")

	def test_network_error_becomes_jira_error(self):
		with patch(REQUEST, side_effect=requests.ConnectionError()):
			self.assertRaises(JiraError, jira_request, "GET", "/rest/api/3/myself")

	def test_disabled_connection_is_refused(self):
		frappe.db.set_single_value("Jira Settings", "enabled", 0)
		frappe.clear_document_cache("Jira Settings", "Jira Settings")
		self.assertRaises(JiraError, jira_request, "GET", "/rest/api/3/myself")

	def test_connection_records_account(self):
		me = {"displayName": "ERP Bot", "emailAddress": "bot@example.com", "accountId": "abc"}
		with patch(REQUEST, return_value=fake_response(payload=me)):
			result = run_test_connection()
		self.assertEqual(result["account_id"], "abc")
		settings = frappe.get_doc("Jira Settings")
		self.assertEqual(settings.connection_status, "Đã kết nối")
		self.assertIn("ERP Bot", settings.connected_as)
