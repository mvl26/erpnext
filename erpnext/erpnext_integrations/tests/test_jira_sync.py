# Copyright (c) 2026, Miyano Vietnam and contributors
# For license information, please see license.txt

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import get_datetime

from erpnext.erpnext_integrations import jira_sync

SYNC_REQUEST = "erpnext.erpnext_integrations.jira_sync.jira_request"


def make_issue(key, summary="Việc", status="To Do", updated="2026-11-30T16:12:00.000+0700"):
	return {
		"key": key,
		"fields": {
			"summary": summary,
			"status": {"name": status},
			"issuetype": {"name": "Task"},
			"priority": {"name": "Medium"},
			"assignee": {"displayName": "Tiến Tân"},
			"reporter": None,
			"duedate": "2026-12-15",
			"created": "2026-11-30T10:00:00.000+0700",
			"updated": updated,
			"labels": ["a", "b"],
			"project": {"key": key.split("-")[0]},
			"description": {
				"type": "doc",
				"version": 1,
				"content": [{"type": "paragraph", "content": [{"type": "text", "text": "Mô tả"}]}],
			},
		},
	}


class FakeSearch:
	def __init__(self, pages):
		self.pages = pages
		self.calls = []

	def __call__(self, method, path, settings=None, quiet=False, **kwargs):
		assert path == "/rest/api/3/search/jql"
		self.calls.append(kwargs["params"])
		index = len(self.calls) - 1
		last = index == len(self.pages) - 1
		return {
			"issues": self.pages[index],
			"nextPageToken": None if last else f"p{index + 1}",
			"isLast": last,
		}


class TestJiraSync(FrappeTestCase):
	def setUp(self):
		settings = frappe.get_doc("Jira Settings")
		settings.update(
			{
				"enabled": 1,
				"site_url": "https://example.atlassian.net",
				"auth_email": "bot@example.com",
				"api_token": "test-token",
				"default_project_key": "TEST",
				"sync_project_keys": "",
				"last_issue_sync": None,
			}
		)
		settings.save()

	def test_project_keys_rejects_unsafe_values(self):
		settings = frappe._dict(sync_project_keys='aihw, PROJ, x") OR 1=1', default_project_key="")
		self.assertEqual(jira_sync.project_keys(settings), ["AIHW", "PROJ"])

	def test_incremental_jql(self):
		now = get_datetime("2026-11-30 12:00:00")
		self.assertNotIn("updated >=", jira_sync.build_jql(["A"], None, now))
		jql = jira_sync.build_jql(["A", "B"], "2026-11-30 11:00:00", now)
		self.assertIn("project in (A,B)", jql)
		self.assertIn('updated >= "-70m"', jql)

	def test_adf_to_text(self):
		adf = {
			"type": "doc",
			"content": [
				{"type": "paragraph", "content": [{"type": "text", "text": "Dòng 1"}]},
				{"type": "paragraph", "content": [{"type": "text", "text": "Dòng 2"}]},
			],
		}
		self.assertEqual(jira_sync.adf_to_text(adf), "Dòng 1\nDòng 2")

	def test_parse_datetime_has_no_tz(self):
		dt = jira_sync.parse_jira_datetime("2026-11-30T16:12:00.123+0700")
		self.assertIsNone(dt.tzinfo)

	def test_pull_creates_then_updates(self):
		fake = FakeSearch([[make_issue("TEST-1"), make_issue("TEST-2")], [make_issue("TEST-3")]])
		with patch(SYNC_REQUEST, side_effect=fake):
			result = jira_sync.pull_issues()
		self.assertEqual(result["created"], 3)
		self.assertEqual(len(fake.calls), 2)
		self.assertEqual(fake.calls[1]["nextPageToken"], "p1")
		self.assertTrue(frappe.db.get_single_value("Jira Settings", "last_issue_sync"))

		doc = frappe.get_doc("Jira Issue", "TEST-1")
		self.assertEqual(doc.summary, "Việc")
		self.assertEqual(doc.description, "Mô tả")
		self.assertEqual(doc.issue_url, "https://example.atlassian.net/browse/TEST-1")

		changed = make_issue(
			"TEST-1", summary="Việc đã sửa", status="Done", updated="2026-11-30T17:00:00.000+0700"
		)
		with patch(SYNC_REQUEST, side_effect=FakeSearch([[changed, make_issue("TEST-2")]])):
			result = jira_sync.pull_issues()
		self.assertEqual((result["created"], result["updated"], result["unchanged"]), (0, 1, 1))
		self.assertEqual(frappe.db.get_value("Jira Issue", "TEST-1", "status"), "Done")

	def test_issue_created_from_erp_links_back(self):
		task = frappe.get_doc({"doctype": "Task", "subject": "Từ ERP", "description": "Mô tả"}).insert()
		task.db_set("jira_issue_key", "TEST-7")
		with patch(SYNC_REQUEST, side_effect=FakeSearch([[make_issue("TEST-7", status="In Progress")]])):
			jira_sync.pull_issues()
		issue = frappe.get_doc("Jira Issue", "TEST-7")
		self.assertEqual((issue.reference_doctype, issue.reference_name), ("Task", task.name))
		self.assertEqual(frappe.db.get_value("Task", task.name, "jira_status"), "In Progress")
