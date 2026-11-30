# Copyright (c) 2026, Pixfar and contributors
# For license information, please see license.txt

"""One row per warehouse, summarizing the same figures the (per-transaction)
Daily Cash Summary Report shows in detail over the selected date range:
invoice count, sales/discount/due/collection totals, fund transfer income,
expense total, bank deposit total, and the resulting net cash movement and
closing balance.

Reuses the warehouse-scoped query helpers from daily_cash_summary_report.py
(Sales Invoice via `set_warehouse`, Expense Claim via `custom_warehouse`,
Fund Transfer via Payment Entry Internal Transfer + `custom_warehouse` plus
manual Journal Entry adjustments against the warehouse's Cash / Bank
Accounts, BSP Daily Deposit via its own `warehouse` field) so the figures
always match that report and posawesome's daily cash summary PDF -- see
that module's docstring for the full accounting model this mirrors.
"""

import frappe
from frappe import _
from frappe.utils import flt, getdate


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

	columns = get_columns()
	data = get_data(filters, from_date, to_date)
	return columns, data


def get_columns():
	return [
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
		{"label": _("Sales"), "fieldname": "total_sales_amount", "fieldtype": "Currency", "width": 120},
		{"label": _("Discount"), "fieldname": "total_discount", "fieldtype": "Currency", "width": 110},
		{"label": _("Due"), "fieldname": "total_due", "fieldtype": "Currency", "width": 110},
		{"label": _("Collection"), "fieldname": "total_collection", "fieldtype": "Currency", "width": 120},
		{"label": _("Purchase Paid"), "fieldname": "purchase_paid", "fieldtype": "Currency", "width": 120},
		{
			"label": _("Fund Transfer"),
			"fieldname": "fund_transfer_income",
			"fieldtype": "Currency",
			"width": 130,
		},
		{"label": _("Expense"), "fieldname": "total_expense", "fieldtype": "Currency", "width": 110},
		{"label": _("Net Cash"), "fieldname": "net_cash_balance", "fieldtype": "Currency", "width": 120},
		{"label": _("Bank Deposit"), "fieldname": "bank_deposit", "fieldtype": "Currency", "width": 120},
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


def _get_report_functions():
	# Lazy import: avoids a hard import-time dependency between report
	# modules, matching the same pattern posawesome's daily_cash_summary_pdf
	# already uses to reuse these same functions.
	from bsp_engineering.bsp_engineering.report.daily_cash_summary_report.daily_cash_summary_report import (
		get_deposits,
		get_expense_claims,
		get_fund_transfers,
		get_gl_balance,
		get_opening_balances,
		get_purchase_invoices,
		get_sales_invoices,
	)

	return (
		get_sales_invoices,
		get_purchase_invoices,
		get_expense_claims,
		get_deposits,
		get_fund_transfers,
		get_opening_balances,
		get_gl_balance,
	)


def _empty_bucket():
	return {
		"total_invoice": 0,
		"total_sales_amount": 0.0,
		"total_discount": 0.0,
		"total_due": 0.0,
		"total_collection": 0.0,
		"purchase_paid": 0.0,
		"fund_transfer_income": 0.0,
		"total_expense": 0.0,
		"bank_deposit": 0.0,
	}


def get_data(filters, from_date, to_date):
	from bsp_engineering.utils.report_permissions import (
		check_warehouse_filter,
		filter_permitted_warehouses,
	)

	company = filters.company
	# MultiSelectList may send a list, JSON string, or a single name.
	from bsp_engineering.bsp_engineering.report.daily_cash_summary_report.daily_cash_summary_report import (
		_normalize_warehouses,
	)

	warehouse = _normalize_warehouses(filters.get("warehouse"))
	check_warehouse_filter(warehouse)
	(
		get_sales_invoices,
		get_purchase_invoices,
		get_expense_claims,
		get_deposits,
		get_fund_transfers,
		get_opening_balances,
		get_gl_balance,
	) = _get_report_functions()

	sales_invoices = get_sales_invoices(company, warehouse, from_date, to_date)
	purchase_invoices = get_purchase_invoices(company, warehouse, from_date, to_date)
	expense_claims = get_expense_claims(company, warehouse, from_date, to_date)
	deposits = get_deposits(company, warehouse, from_date, to_date)
	fund_transfers = get_fund_transfers(company, warehouse, from_date, to_date)
	opening_balances = get_opening_balances(company, warehouse, from_date)

	totals_by_wh = {}
	warehouses = set(opening_balances.keys())

	def bucket(wh):
		warehouses.add(wh)
		return totals_by_wh.setdefault(wh, _empty_bucket())

	for inv in sales_invoices:
		b = bucket(inv.warehouse)
		b["total_invoice"] += 1
		b["total_sales_amount"] += flt(inv.grand_total) + flt(inv.discount_amount)
		b["total_discount"] += flt(inv.discount_amount)
		b["total_due"] += flt(inv.outstanding_amount)
		b["total_collection"] += flt(inv.grand_total) - flt(inv.outstanding_amount)

	for inv in purchase_invoices:
		bucket(inv.warehouse)["purchase_paid"] += flt(inv.grand_total) - flt(inv.outstanding_amount)

	for row in fund_transfers:
		bucket(row.warehouse)["fund_transfer_income"] += flt(row.amount)

	for row in expense_claims:
		bucket(row.warehouse)["total_expense"] += flt(row.grand_total)

	for row in deposits:
		bucket(row.warehouse)["bank_deposit"] += flt(row.amount)

	# A warehouse/territory-restricted user sees only their own rows (and a
	# Total of those alone).
	warehouses = set(filter_permitted_warehouses(list(warehouses)))
	if not warehouses:
		return []

	warehouse_names = {
		w.name: w.warehouse_name
		for w in frappe.get_all(
			"Warehouse",
			filters={"name": ["in", list(warehouses)]},
			fields=["name", "warehouse_name"],
		)
	}

	from bsp_engineering.utils.warehouse_accounts import get_accounts_for_warehouse
	from bsp_engineering.utils.warehouse_sort import sort_warehouses

	data = []
	# Rows follow BSP's official warehouse order (Warehouse Sort Order).
	for wh in sort_warehouses(warehouses):
		b = totals_by_wh.get(wh) or _empty_bucket()
		net_cash_balance = (
			b["total_collection"] + b["fund_transfer_income"] - b["total_expense"] - b["purchase_paid"]
		)
		opening = flt(opening_balances.get(wh))
		formula_closing = opening + net_cash_balance - b["bank_deposit"]

		wh_accounts = get_accounts_for_warehouse(wh)
		if wh_accounts:
			# GL-mapped warehouse: Closing Cash Balance is the *real* ledger
			# balance as of to_date (get_gl_balance) -- the same figure
			# Trial Balance shows -- not the arithmetic derivation, which is
			# blind to anything posted to the account outside the
			# transaction types this report tracks. Other Ledger Activity
			# surfaces that gap explicitly instead of hiding it.
			closing_cash_balance = get_gl_balance(wh_accounts, company, to_date)
			other_ledger_activity = closing_cash_balance - formula_closing
		else:
			closing_cash_balance = formula_closing
			other_ledger_activity = 0.0

		data.append(
			{
				"warehouse": wh,
				"warehouse_name": warehouse_names.get(wh, wh),
				"opening_balance": opening,
				"total_invoice": b["total_invoice"],
				"total_sales_amount": b["total_sales_amount"],
				"total_discount": b["total_discount"],
				"total_due": b["total_due"],
				"total_collection": b["total_collection"],
				"purchase_paid": b["purchase_paid"],
				"fund_transfer_income": b["fund_transfer_income"],
				"total_expense": b["total_expense"],
				"net_cash_balance": net_cash_balance,
				"bank_deposit": b["bank_deposit"],
				"other_ledger_activity": other_ledger_activity,
				"closing_cash_balance": closing_cash_balance,
			}
		)

	return data
