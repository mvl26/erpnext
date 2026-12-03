# Copyright (c) 2026, Công ty TNHH Miyano Việt Nam

"""Đơn bán hàng đã Cancel phải mang trạng thái workflow hủy.

Frappe bỏ qua workflow khi Cancel (`Document.cancel` chỉ chạy `before_cancel`, không
chạy `validate_workflow`), nên `workflow_state` đứng yên ở "Đã xác nhận" trong khi
`docstatus` đã là 2. Đơn lệch như vậy còn hiện nút chuyển trạng thái, bấm vào thì
Frappe báo "Illegal Document Status for Đã hủy" (đi từ docstatus 2 sang 2).
"""

import frappe
from frappe.model.workflow import WorkflowTransitionError, apply_workflow, get_transitions
from frappe.tests.utils import FrappeTestCase

from unittest.mock import patch

from frappe.utils import add_days, nowdate

# Server Script của site (ràng buộc hợp đồng, giá khung…) không thuộc phạm vi bài này.
KHONG_SERVER_SCRIPT = patch("frappe.model.document.run_server_script_for_doc_event", lambda *a, **k: None)

WF = "_Test SO Trang Thai Huy"
NHAP, XAC_NHAN, DA_HUY = "_T Nháp", "_T Đã xác nhận", "_T Đã hủy"


def _tao_workflow(co_state_huy=True, co_buoc_huy=False):
	for state in (NHAP, XAC_NHAN, DA_HUY):
		if not frappe.db.exists("Workflow State", state):
			frappe.get_doc({"doctype": "Workflow State", "workflow_state_name": state}).insert()
	for action in ("_T Xác nhận", "_T Hủy"):
		if not frappe.db.exists("Workflow Action Master", action):
			frappe.get_doc({"doctype": "Workflow Action Master", "workflow_action_name": action}).insert()

	states = [
		{"state": NHAP, "doc_status": "0", "allow_edit": "Sales User"},
		{"state": XAC_NHAN, "doc_status": "1", "allow_edit": "Sales Manager"},
	]
	transitions = [
		{"state": NHAP, "action": "_T Xác nhận", "next_state": XAC_NHAN, "allowed": "Sales User"},
	]
	if co_state_huy:
		states.append({"state": DA_HUY, "doc_status": "2", "allow_edit": "Sales Manager"})
	if co_buoc_huy:
		transitions.append(
			{"state": XAC_NHAN, "action": "_T Hủy", "next_state": DA_HUY, "allowed": "Sales Manager"}
		)
	wf = frappe.get_doc(
		{
			"doctype": "Workflow",
			"workflow_name": WF,
			"document_type": "Sales Order",
			"is_active": 1,
			"workflow_state_field": "workflow_state",
			"states": states,
			"transitions": transitions,
		}
	)
	wf.insert(ignore_permissions=True)
	frappe.clear_cache(doctype="Sales Order")
	return wf


def make_sales_order(do_not_submit=False):
	"""Đơn tối thiểu dựng từ dữ liệu sẵn có của site.

	Không dùng `test_sales_order.make_sales_order`: hàm đó cần bộ `_Test Company`, mà
	site phát triển của Miyano không có và không nên bị nạp thêm công ty thử.
	"""
	company = frappe.defaults.get_global_default("company") or frappe.db.get_value("Company", {}, "name")
	customer = frappe.db.get_value("Customer", {"disabled": 0}, "name")
	item = frappe.db.get_value(
		"Item", {"disabled": 0, "is_sales_item": 1, "has_variants": 0, "is_stock_item": 1}, "name"
	)
	warehouse = frappe.db.get_value("Warehouse", {"company": company, "is_group": 0, "disabled": 0}, "name")
	so = frappe.get_doc(
		{
			"doctype": "Sales Order",
			"company": company,
			"customer": customer,
			"transaction_date": nowdate(),
			"delivery_date": add_days(nowdate(), 7),
			"items": [{"item_code": item, "qty": 1, "rate": 100000, "warehouse": warehouse}],
		}
	)
	so.flags.ignore_permissions = True
	with KHONG_SERVER_SCRIPT:
		so.insert()
		if not do_not_submit:
			so.submit()
	return so


def _tat_moc_huy_cua_app_khac(test):
	"""`miyano_portal` (nếu cài) cũng đặt state hủy ở `before_cancel`. Tắt đi để bài này
	kiểm đúng phần của erpnext, không xanh nhờ app khác."""
	try:
		import miyano_portal.huy_don  # noqa: F401
	except ImportError:
		return
	p = patch("miyano_portal.huy_don.dat_trang_thai_huy", lambda *a, **k: None)
	p.start()
	test.addCleanup(p.stop)


class TestSalesOrderTrangThaiHuy(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		_tat_moc_huy_cua_app_khac(self)
		# Đơn được duyệt TRƯỚC khi có workflow thử, rồi gán state đã duyệt bằng tay:
		# bài này kiểm bước hủy, không kiểm đường duyệt.
		for ten in frappe.get_all("Workflow", {"document_type": "Sales Order", "is_active": 1}, pluck="name"):
			frappe.db.set_value("Workflow", ten, "is_active", 0)
		frappe.clear_cache(doctype="Sales Order")
		self.so = make_sales_order()

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()
		frappe.clear_cache(doctype="Sales Order")

	def _da_xac_nhan(self):
		self.so.db_set("workflow_state", XAC_NHAN)
		self.so.reload()

	def test_cancel_chuyen_sang_trang_thai_huy(self):
		_tao_workflow()
		self._da_xac_nhan()

		self.so.cancel()

		self.so.reload()
		self.assertEqual(self.so.docstatus, 2)
		self.assertEqual(self.so.status, "Cancelled")
		self.assertEqual(self.so.workflow_state, DA_HUY)

	def test_don_da_huy_khong_con_nut_chuyen_trang_thai(self):
		"""Gốc của "Illegal Document Status for Đã hủy": workflow có bước Đã xác nhận → Đã hủy,
		đơn hủy bằng nút Cancel còn mang "Đã xác nhận" nên vẫn hiện bước đó."""
		wf = _tao_workflow(co_buoc_huy=True)
		self._da_xac_nhan()

		self.so.cancel()
		self.so.reload()

		self.assertEqual(get_transitions(self.so, wf), [])
		with self.assertRaises(WorkflowTransitionError):
			apply_workflow(self.so, "_T Hủy")

	def test_huy_qua_buoc_workflow_giu_nguyen_trang_thai(self):
		_tao_workflow(co_buoc_huy=True)
		self._da_xac_nhan()

		doc = apply_workflow(self.so, "_T Hủy")

		self.assertEqual((doc.docstatus, doc.workflow_state), (2, DA_HUY))

	def test_workflow_khong_co_state_huy_thi_de_nguyen(self):
		_tao_workflow(co_state_huy=False)
		self._da_xac_nhan()

		self.so.cancel()

		self.so.reload()
		self.assertEqual((self.so.docstatus, self.so.workflow_state), (2, XAC_NHAN))

	def test_khong_co_workflow_van_huy_duoc(self):
		self.so.cancel()

		self.assertEqual(self.so.docstatus, 2)

	def test_patch_sua_don_da_huy_con_lech(self):
		from erpnext.patches.v15_0 import dong_bo_trang_thai_huy_sales_order as patch

		_tao_workflow()
		self._da_xac_nhan()
		self.so.cancel()
		# Dựng lại đúng tình trạng trên site: đơn đã hủy mà state còn "Đã xác nhận".
		frappe.db.set_value("Sales Order", self.so.name, "workflow_state", XAC_NHAN, update_modified=False)
		don_nhap = make_sales_order(do_not_submit=True)
		frappe.db.set_value("Sales Order", don_nhap.name, "workflow_state", NHAP, update_modified=False)
		modified = frappe.db.get_value("Sales Order", self.so.name, "modified")

		patch.execute()

		self.assertEqual(frappe.db.get_value("Sales Order", self.so.name, "workflow_state"), DA_HUY)
		self.assertEqual(frappe.db.get_value("Sales Order", self.so.name, "modified"), modified)
		self.assertEqual(frappe.db.get_value("Sales Order", don_nhap.name, "workflow_state"), NHAP)
		patch.execute()  # chạy lại được
		self.assertEqual(frappe.db.get_value("Sales Order", self.so.name, "workflow_state"), DA_HUY)


NGUOI_BAN = "_test_so_xoa_sales_user@example.com"
TRUONG_PHONG = "_test_so_xoa_sales_manager@example.com"


def _nguoi_dung(email, role):
	if not frappe.db.exists("User", email):
		frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": email.split("@")[0],
				"send_welcome_email": 0,
				"roles": [{"role": role}],
			}
		).insert(ignore_permissions=True)
	return email


class TestXoaDonDaHuy(FrappeTestCase):
	"""Đơn ĐÃ HỦY xoá được bởi trưởng bộ phận kinh doanh; đơn nháp, đơn đã duyệt thì không."""

	def setUp(self):
		frappe.set_user("Administrator")
		_tat_moc_huy_cua_app_khac(self)
		_nguoi_dung(NGUOI_BAN, "Sales User")
		_nguoi_dung(TRUONG_PHONG, "Sales Manager")
		self.so = make_sales_order()

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()
		frappe.clear_cache(doctype="Sales Order")

	def _xoa(self, ten, user):
		from erpnext.selling.doctype.sales_order.sales_order import xoa_don_da_huy

		frappe.set_user(user)
		try:
			xoa_don_da_huy(ten)
		finally:
			frappe.set_user("Administrator")

	def test_truong_phong_xoa_duoc_don_da_huy(self):
		self.so.cancel()

		self._xoa(self.so.name, TRUONG_PHONG)

		self.assertFalse(frappe.db.exists("Sales Order", self.so.name))
		self.assertFalse(frappe.db.exists("Sales Order Item", {"parent": self.so.name}))

	def test_nguoi_ban_khong_xoa_duoc(self):
		self.so.cancel()

		with self.assertRaises(frappe.PermissionError):
			self._xoa(self.so.name, NGUOI_BAN)

		self.assertTrue(frappe.db.exists("Sales Order", self.so.name))

	def test_don_da_duyet_va_don_nhap_khong_xoa_duoc(self):
		don_nhap = make_sales_order(do_not_submit=True)

		for ten in (self.so.name, don_nhap.name):
			with self.assertRaisesRegex(frappe.ValidationError, "đã hủy"):
				self._xoa(ten, TRUONG_PHONG)
			self.assertTrue(frappe.db.exists("Sales Order", ten))

	def test_con_chung_tu_lien_ket_thi_chan_va_neu_ten_chung_tu(self):
		from erpnext.selling.doctype.sales_order.sales_order import make_material_request

		with KHONG_SERVER_SCRIPT:
			mr = make_material_request(self.so.name)
			mr.schedule_date = add_days(nowdate(), 7)
			mr.flags.ignore_permissions = True
			mr.insert()
		self.so.reload()
		self.so.cancel()

		with self.assertRaises(frappe.LinkExistsError) as ctx:
			self._xoa(self.so.name, TRUONG_PHONG)

		self.assertIn(mr.name, str(ctx.exception))
		self.assertTrue(frappe.db.exists("Sales Order", self.so.name))
