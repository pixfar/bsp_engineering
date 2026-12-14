# Copyright (c) 2026, Pixfar and contributors
# For license information, please see license.txt

"""Cash Flow Summary Report: warehouse rows from Warehouse Wise Daily Cash
Summary, with the single Sales column expanded into Report Group sales
columns from Warehouse Wise Total Sales Value Report
(BSP Production / Outsource Item / RFL / N. Poly / Not Set / …).
"""

import frappe
from frappe import _
from frappe.utils import flt, getdate

from bsp_engineering.utils.item_warehouse_matrix import hide_zero_flags
from bsp_engineering.utils.warehouse_row_reports import (
	_report_groups,
	ensure_default_report_groups,
	sales_value_by_report_group,
)


CASH_MONEY_FIELDS = (
	"opening_balance",
	"total_sales_amount",
	"total_discount",
	"total_due",
	"total_collection",
	"purchase_paid",
	"fund_transfer_income",
	"total_expense",
	"net_cash_balance",
	"bank_deposit",
	"other_ledger_activity",
	"closing_cash_balance",
)


def execute(filters=None):
	filters = frappe._dict(filters or {})
	if not filters.get("company"):
		frappe.throw(_("Please select a Company."))
	if not filters.get("from_date") or not filters.get("to_date"):
		frappe.throw(_("Please select a date range."))

	from_date = getdate(filters.from_date)
	to_date = getdate(filters.to_date)
	if from_date > to_date:
		frappe.throw(_("From Date cannot be after To Date."))

	ensure_default_report_groups()
	groups = _report_groups()
	group_fields = {
		group: frappe.scrub(group) or f"group_{idx}" for idx, group in enumerate(groups)
	}

	columns = get_columns(groups, group_fields)
	data = get_data(filters, from_date, to_date, group_fields)

	hide_cols, hide_rows = hide_zero_flags(filters)
	if hide_rows:
		data = [row for row in data if _row_has_activity(row, group_fields)]
	if hide_cols:
		active = {
			field
			for field in group_fields.values()
			if any(flt(row.get(field)) for row in data)
		}
		columns = [
			column
			for column in columns
			if column["fieldname"] not in group_fields.values()
			or column["fieldname"] in active
		]

	return columns, data


def get_columns(groups, group_fields):
	columns = [
		{
			"label": _("Warehouse / Location"),
			"fieldname": "warehouse_name",
			"fieldtype": "Data",
			"width": 200,
		},
		{
			"label": _("Opening Bal."),
			"fieldname": "opening_balance",
			"fieldtype": "Currency",
			"width": 130,
		},
		{"label": _("Invoices"), "fieldname": "total_invoice", "fieldtype": "Int", "width": 90},
	]
	for group in groups:
		columns.append(
			{
				"label": _("{0} Sales").format(group),
				"fieldname": group_fields[group],
				"fieldtype": "Currency",
				"width": 140,
			}
		)
	columns.extend(
		[
			{
				"label": _("Total Sales"),
				"fieldname": "total_sales_amount",
				"fieldtype": "Currency",
				"width": 120,
			},
			{"label": _("Discount"), "fieldname": "total_discount", "fieldtype": "Currency", "width": 110},
			{"label": _("Due"), "fieldname": "total_due", "fieldtype": "Currency", "width": 110},
			{
				"label": _("Collection"),
				"fieldname": "total_collection",
				"fieldtype": "Currency",
				"width": 120,
			},
			{
				"label": _("Purchase Paid"),
				"fieldname": "purchase_paid",
				"fieldtype": "Currency",
				"width": 120,
			},
			{
				"label": _("Fund Transfer"),
				"fieldname": "fund_transfer_income",
				"fieldtype": "Currency",
				"width": 130,
			},
			{"label": _("Expense"), "fieldname": "total_expense", "fieldtype": "Currency", "width": 110},
			{
				"label": _("Net Cash"),
				"fieldname": "net_cash_balance",
				"fieldtype": "Currency",
				"width": 120,
			},
			{
				"label": _("Bank Deposit"),
				"fieldname": "bank_deposit",
				"fieldtype": "Currency",
				"width": 120,
			},
			{
				"label": _("Other Ledger"),
				"fieldname": "other_ledger_activity",
				"fieldtype": "Currency",
				"width": 120,
			},
			{
				"label": _("Closing Cash"),
				"fieldname": "closing_cash_balance",
				"fieldtype": "Currency",
				"width": 130,
			},
		]
	)
	return columns


def get_data(filters, from_date, to_date, group_fields):
	from bsp_engineering.bsp_engineering.report.warehouse_wise_daily_cash_summary_report.warehouse_wise_daily_cash_summary_report import (
		get_data as get_cash_summary_data,
	)

	cash_rows = get_cash_summary_data(filters, from_date, to_date)
	sales_by_wh = _sales_by_warehouse(filters, group_fields)

	data = []
	for row in cash_rows:
		merged = dict(row)
		sales = sales_by_wh.get(row.get("warehouse"), {})
		for field in group_fields.values():
			merged[field] = flt(sales.get(field))
		data.append(merged)
	return data


def _sales_by_warehouse(filters, group_fields):
	"""Sales-by-report-group keyed by warehouse name. Zero-hide flags are
	handled on the combined report, so clear them before the sales helper
	runs its own trim."""
	sales_filters = frappe._dict(filters)
	sales_filters.hide_zero_columns = 0
	sales_filters.hide_zero_rows = 0
	_columns, sales_rows = sales_value_by_report_group(sales_filters)
	by_wh = {}
	for row in sales_rows:
		by_wh[row.get("warehouse")] = {
			field: flt(row.get(field)) for field in group_fields.values()
		}
	return by_wh


def _row_has_activity(row, group_fields):
	if flt(row.get("total_invoice")):
		return True
	for field in CASH_MONEY_FIELDS:
		if flt(row.get(field)):
			return True
	return any(flt(row.get(field)) for field in group_fields.values())
