"""Đơn bán hàng đã Cancel phải mang state hủy của workflow.

Trước bản sửa này, bấm Cancel để lại `workflow_state` cũ ("Đã xác nhận") trên đơn đã
`docstatus = 2`. Patch đưa các đơn đó về state hủy của workflow đang chạy.

Không có workflow, workflow không có state `doc_status 2`, hoặc không còn đơn lệch thì
không làm gì. Chạy lại được.
"""

import frappe

from erpnext.selling.doctype.sales_order.sales_order import trang_thai_huy_cua_workflow


def execute():
	cau_hinh = trang_thai_huy_cua_workflow("Sales Order")
	if not cau_hinh:
		return
	truong, da_huy = cau_hinh
	if not frappe.db.has_column("Sales Order", truong):
		return

	so = frappe.qb.DocType("Sales Order")
	# Ghi thẳng: không bắn hook hay thông báo, giữ nguyên `modified` của chứng từ.
	(
		frappe.qb.update(so)
		.set(so[truong], da_huy[0])
		.where(so.docstatus == 2)
		.where(so[truong].isnull() | so[truong].notin(da_huy))
		.run()
	)
