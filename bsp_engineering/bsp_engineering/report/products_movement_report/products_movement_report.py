# Copyright (c) 2026, Pixfar and contributors
# For license information, please see license.txt

"""Products Movement Report.

Opening + all stock In movements - all stock Out movements = Current Stock.
Only vouchers that actually moved stock are counted (update_stock invoices,
submitted Delivery Notes / Purchase Receipts, submitted Stock Entries).
In-transit warehouses are excluded so undelivered transfers do not inflate
destination / available stock.
"""

import frappe
from frappe import _
from frappe.query_builder import DocType
from frappe.query_builder.functions import Coalesce, Sum
from frappe.utils import cint, flt

from bsp_engineering.utils.item_category_sort import (
	get_item_sort_map,
	sort_rows_by_item_category,
)
from bsp_engineering.utils.item_warehouse_matrix import (
	date_range,
	get_matrix_warehouses,
	restrict_items,
)

# Qty fields that increase warehouse stock in the period.
IN_FIELDS = (
	"purchase_qty",
	"transfer_received",
	"material_receipt",
	"sales_return",
	"production",
)

# Qty fields that decrease warehouse stock in the period.
OUT_FIELDS = (
	"sales_qty",
	"transfer_send",
	"material_issue",
	"purchase_return",
	"raw_materials",
)


def _columns():
	"""Column order: Opening → Stock In → Stock Out → Closing.

	Simple production view:
	- Production (In) = goods coming from Manufacture
	- Raw Materials (Out) = materials used in Manufacture
	Material Transfer for Manufacture is counted under Transfer In/Out.
	"""
	return [
		{
			"label": _("Item Code"),
			"fieldname": "item_code",
			"fieldtype": "Link",
			"options": "Item",
			"width": 130,
		},
		{"label": _("Item Name"), "fieldname": "item_name", "fieldtype": "Data", "width": 220},
		{
			"label": _("Item Group"),
			"fieldname": "item_group",
			"fieldtype": "Link",
			"options": "Item Group",
			"width": 140,
		},
		{"label": _("Opening Qty"), "fieldname": "opening_qty", "fieldtype": "Float", "width": 110},
		# --- Stock In ---
		{"label": _("Purchase Qty"), "fieldname": "purchase_qty", "fieldtype": "Float", "width": 110},
		{
			"label": _("Transfer Received"),
			"fieldname": "transfer_received",
			"fieldtype": "Float",
			"width": 130,
		},
		{
			"label": _("Material Receipt"),
			"fieldname": "material_receipt",
			"fieldtype": "Float",
			"width": 130,
		},
		{"label": _("Sales Return"), "fieldname": "sales_return", "fieldtype": "Float", "width": 110},
		{
			"label": _("Production"),
			"fieldname": "production",
			"fieldtype": "Float",
			"width": 110,
			"description": _("Stock In from production (Manufacture finished goods)."),
		},
		{"label": _("Total In Qty"), "fieldname": "total_in_qty", "fieldtype": "Float", "width": 110},
		# --- Stock Out ---
		{"label": _("Sales Qty"), "fieldname": "sales_qty", "fieldtype": "Float", "width": 100},
		{"label": _("Transfer Send"), "fieldname": "transfer_send", "fieldtype": "Float", "width": 120},
		{
			"label": _("Material Issue"),
			"fieldname": "material_issue",
			"fieldtype": "Float",
			"width": 120,
		},
		{
			"label": _("Purchase Return"),
			"fieldname": "purchase_return",
			"fieldtype": "Float",
			"width": 120,
		},
		{
			"label": _("Raw Materials"),
			"fieldname": "raw_materials",
			"fieldtype": "Float",
			"width": 120,
			"description": _("Stock Out of materials used in production (Manufacture)."),
		},
		{"label": _("Total Out Qty"), "fieldname": "total_out_qty", "fieldtype": "Float", "width": 110},
		{"label": _("Current Stock"), "fieldname": "current_stock", "fieldtype": "Float", "width": 120},
		{"label": _("Low Stock"), "fieldname": "low_stock", "fieldtype": "Float", "width": 100},
		{"label": _("Stock Status"), "fieldname": "stock_status", "fieldtype": "Data", "width": 110},
	]


def _blank_row(item_code, item_name="", item_group=""):
	row = {
		"item_code": item_code,
		"item_name": item_name,
		"item_group": item_group,
		"opening_qty": 0.0,
		"total_in_qty": 0.0,
		"total_out_qty": 0.0,
		"current_stock": 0.0,
		"low_stock": 0.0,
		"stock_status": "",
	}
	for fieldname in IN_FIELDS + OUT_FIELDS:
		row[fieldname] = 0.0
	return row


def _add_qty(by_code, rows, fieldname):
	for entry in rows:
		item_code = entry.get("item_code")
		if not item_code:
			continue
		row = by_code.setdefault(
			item_code,
			_blank_row(item_code, entry.get("item_name") or "", entry.get("item_group") or ""),
		)
		if not row.get("item_name") and entry.get("item_name"):
			row["item_name"] = entry.get("item_name")
		if not row.get("item_group") and entry.get("item_group"):
			row["item_group"] = entry.get("item_group")
		row[fieldname] = flt(row.get(fieldname)) + flt(entry.get("qty"))


def _opening_stock_entries(filters, to_date):
	"""Stock Entry vouchers marked is_opening=Yes (ERPNext Stock Balance rule)."""
	entry = DocType("Stock Entry")
	query = (
		frappe.qb.from_(entry)
		.select(entry.name)
		.where(entry.docstatus == 1)
		.where(entry.is_opening == "Yes")
		.where(entry.posting_date <= to_date)
	)
	if filters.get("company"):
		query = query.where(entry.company == filters.company)
	return [row.name for row in query.run(as_dict=True)]


def _opening_qty(filters, warehouse_names, from_date, to_date):
	"""Stock before from_date, plus opening Stock Entries inside the period.

	Matches ERPNext Stock Balance: posting_date < from_date OR voucher is
	is_opening=Yes.
	"""
	item = DocType("Item")
	ledger = DocType("Stock Ledger Entry")
	opening_vouchers = _opening_stock_entries(filters, to_date)

	conditions = (ledger.is_cancelled == 0) & (ledger.warehouse.isin(warehouse_names))
	if filters.get("company"):
		conditions &= ledger.company == filters.company

	date_condition = ledger.posting_date < from_date
	if opening_vouchers:
		date_condition |= (ledger.voucher_type == "Stock Entry") & (
			ledger.voucher_no.isin(opening_vouchers)
		)

	query = (
		frappe.qb.from_(ledger)
		.inner_join(item)
		.on(item.name == ledger.item_code)
		.select(
			item.name.as_("item_code"),
			item.item_name,
			item.item_group,
			Sum(ledger.actual_qty).as_("qty"),
		)
		.where(conditions)
		.where(date_condition)
		.groupby(item.name, item.item_name, item.item_group)
	)
	query = restrict_items(query, item, filters)
	return query.run(as_dict=True)


def _stock_warehouses(filters):
	"""Leaf warehouses used for movement/current stock, transit excluded.

	Material Transfer dispatch parks qty in the company in-transit warehouse
	until receipt is confirmed -- that warehouse must not count as available
	stock on this report.
	"""
	warehouses = get_matrix_warehouses(filters)
	names = [row.name for row in warehouses]
	if not names:
		return []
	warehouse = DocType("Warehouse")
	rows = (
		frappe.qb.from_(warehouse)
		.select(warehouse.name)
		.where(warehouse.name.isin(names))
		.where(Coalesce(warehouse.warehouse_type, "") != "Transit")
	).run(as_dict=True)
	# Keep original order from get_matrix_warehouses.
	allowed = {row.name for row in rows}
	return [name for name in names if name in allowed]


def _invoice_qty(filters, warehouse_names, parent, child, returns_only=False):
	"""Invoice qty that actually updated stock (update_stock=1 only)."""
	from_date, to_date = date_range(filters)
	invoice = DocType(parent)
	line = DocType(child)
	item = DocType("Item")
	query = (
		frappe.qb.from_(line)
		.inner_join(invoice)
		.on(invoice.name == line.parent)
		.inner_join(item)
		.on(item.name == line.item_code)
		.select(
			item.name.as_("item_code"),
			item.item_name,
			item.item_group,
			Sum(Coalesce(line.stock_qty, line.qty, 0)).as_("qty"),
		)
		.where(invoice.docstatus == 1)
		.where(invoice.update_stock == 1)
		.where(line.parenttype == parent)
		.where(line.parentfield == "items")
		.where(invoice.posting_date[from_date:to_date])
		.where(line.warehouse.isin(warehouse_names))
		.groupby(item.name, item.item_name, item.item_group)
	)
	if filters.get("company"):
		query = query.where(invoice.company == filters.company)
	if returns_only:
		query = query.where(invoice.is_return == 1)
	else:
		query = query.where(Coalesce(invoice.is_return, 0) == 0)
	query = restrict_items(query, item, filters)
	rows = query.run(as_dict=True)
	if returns_only:
		for row in rows:
			row.qty = abs(flt(row.qty))
	return rows


def _stock_voucher_qty(filters, warehouse_names, parent, child, returns_only=False):
	"""Delivery Note / Purchase Receipt qty (these always post stock on submit)."""
	from_date, to_date = date_range(filters)
	voucher = DocType(parent)
	line = DocType(child)
	item = DocType("Item")
	query = (
		frappe.qb.from_(line)
		.inner_join(voucher)
		.on(voucher.name == line.parent)
		.inner_join(item)
		.on(item.name == line.item_code)
		.select(
			item.name.as_("item_code"),
			item.item_name,
			item.item_group,
			Sum(Coalesce(line.stock_qty, line.qty, 0)).as_("qty"),
		)
		.where(voucher.docstatus == 1)
		.where(line.parenttype == parent)
		.where(line.parentfield == "items")
		.where(voucher.posting_date[from_date:to_date])
		.where(line.warehouse.isin(warehouse_names))
		.groupby(item.name, item.item_name, item.item_group)
	)
	if filters.get("company"):
		query = query.where(voucher.company == filters.company)
	if returns_only:
		query = query.where(voucher.is_return == 1)
	else:
		query = query.where(Coalesce(voucher.is_return, 0) == 0)
	query = restrict_items(query, item, filters)
	rows = query.run(as_dict=True)
	if returns_only:
		for row in rows:
			row.qty = abs(flt(row.qty))
	return rows


def _stock_entry_qty(
	filters,
	warehouse_names,
	purpose,
	warehouse_field,
	exclude_opening=True,
	finished_only=None,
):
	from_date, to_date = date_range(filters)
	entry = DocType("Stock Entry")
	line = DocType("Stock Entry Detail")
	item = DocType("Item")
	warehouse_column = line.t_warehouse if warehouse_field == "t_warehouse" else line.s_warehouse
	query = (
		frappe.qb.from_(line)
		.inner_join(entry)
		.on(entry.name == line.parent)
		.inner_join(item)
		.on(item.name == line.item_code)
		.select(
			item.name.as_("item_code"),
			item.item_name,
			item.item_group,
			Sum(Coalesce(line.transfer_qty, line.qty, 0)).as_("qty"),
		)
		.where(entry.docstatus == 1)
		.where(line.parenttype == "Stock Entry")
		.where(entry.purpose == purpose)
		.where(entry.posting_date[from_date:to_date])
		.where(warehouse_column.isin(warehouse_names))
		.groupby(item.name, item.item_name, item.item_group)
	)
	if finished_only is True:
		# Manufacture output / FG produced (not a warehouse filter).
		query = query.where(Coalesce(line.is_finished_item, 0) == 1)
	elif finished_only is False:
		# Raw materials consumed on Manufacture (exclude FG + scrap lines).
		query = query.where(Coalesce(line.is_finished_item, 0) == 0)
		query = query.where(Coalesce(line.is_scrap_item, 0) == 0)
	if exclude_opening:
		# Opening vouchers are counted in Opening Qty, not period In/Out.
		query = query.where(Coalesce(entry.is_opening, "No") != "Yes")
	if filters.get("company"):
		query = query.where(entry.company == filters.company)
	query = restrict_items(query, item, filters)
	return query.run(as_dict=True)


def _low_stock_map(item_codes, warehouse_names):
	if not item_codes or not warehouse_names:
		return {}
	alert_dt = DocType("Item Low Stock Alert")
	rows = (
		frappe.qb.from_(alert_dt)
		.select(alert_dt.parent, Sum(Coalesce(alert_dt.low_stock_qty, 0)).as_("qty"))
		.where(alert_dt.parenttype == "Item")
		.where(alert_dt.parent.isin(item_codes))
		.where(alert_dt.warehouse.isin(warehouse_names))
		.groupby(alert_dt.parent)
	).run(as_dict=True)
	return {row.parent: flt(row.qty) for row in rows}


def _base_items(filters, include_zero_rows):
	if not include_zero_rows:
		return []
	item = DocType("Item")
	query = (
		frappe.qb.from_(item)
		.select(item.name.as_("item_code"), item.item_name, item.item_group)
		.where(item.disabled == 0)
	)
	query = restrict_items(query, item, filters)
	return query.run(as_dict=True)


def execute(filters=None):
	filters = frappe._dict(filters or {})
	from_date, to_date = date_range(filters)
	columns = _columns()

	warehouse_names = _stock_warehouses(filters)
	if not warehouse_names:
		return columns, []

	# Default: only items with In/Out movement in the date range (day-wise
	# movement). Tick Show All Items to include opening-only / idle stock too.
	show_all_items = cint(filters.get("show_all_items"))

	by_code = {}
	for item in _base_items(filters, show_all_items):
		by_code[item.item_code] = _blank_row(item.item_code, item.item_name, item.item_group)

	_add_qty(by_code, _opening_qty(filters, warehouse_names, from_date, to_date), "opening_qty")

	# --- Inbound (only stock-posting vouchers) ---
	_add_qty(
		by_code,
		_invoice_qty(filters, warehouse_names, "Purchase Invoice", "Purchase Invoice Item"),
		"purchase_qty",
	)
	_add_qty(
		by_code,
		_stock_voucher_qty(
			filters, warehouse_names, "Purchase Receipt", "Purchase Receipt Item"
		),
		"purchase_qty",
	)
	_add_qty(
		by_code,
		_stock_entry_qty(filters, warehouse_names, "Material Transfer", "t_warehouse"),
		"transfer_received",
	)
	# Transfers into WIP also count as transfer received.
	_add_qty(
		by_code,
		_stock_entry_qty(
			filters, warehouse_names, "Material Transfer for Manufacture", "t_warehouse"
		),
		"transfer_received",
	)
	_add_qty(
		by_code,
		_stock_entry_qty(filters, warehouse_names, "Material Receipt", "t_warehouse"),
		"material_receipt",
	)
	_add_qty(
		by_code,
		_invoice_qty(
			filters, warehouse_names, "Sales Invoice", "Sales Invoice Item", returns_only=True
		),
		"sales_return",
	)
	_add_qty(
		by_code,
		_stock_voucher_qty(
			filters,
			warehouse_names,
			"Delivery Note",
			"Delivery Note Item",
			returns_only=True,
		),
		"sales_return",
	)
	# Stock In from production (Manufacture finished goods).
	_add_qty(
		by_code,
		_stock_entry_qty(
			filters,
			warehouse_names,
			"Manufacture",
			"t_warehouse",
			finished_only=True,
		),
		"production",
	)

	# --- Outbound (only stock-posting vouchers) ---
	_add_qty(
		by_code,
		_invoice_qty(filters, warehouse_names, "Sales Invoice", "Sales Invoice Item"),
		"sales_qty",
	)
	_add_qty(
		by_code,
		_stock_voucher_qty(
			filters, warehouse_names, "Delivery Note", "Delivery Note Item"
		),
		"sales_qty",
	)
	_add_qty(
		by_code,
		_stock_entry_qty(filters, warehouse_names, "Material Transfer", "s_warehouse"),
		"transfer_send",
	)
	# Transfers out to WIP also count as transfer send.
	_add_qty(
		by_code,
		_stock_entry_qty(
			filters, warehouse_names, "Material Transfer for Manufacture", "s_warehouse"
		),
		"transfer_send",
	)
	_add_qty(
		by_code,
		_stock_entry_qty(filters, warehouse_names, "Material Issue", "s_warehouse"),
		"material_issue",
	)
	_add_qty(
		by_code,
		_invoice_qty(
			filters,
			warehouse_names,
			"Purchase Invoice",
			"Purchase Invoice Item",
			returns_only=True,
		),
		"purchase_return",
	)
	_add_qty(
		by_code,
		_stock_voucher_qty(
			filters,
			warehouse_names,
			"Purchase Receipt",
			"Purchase Receipt Item",
			returns_only=True,
		),
		"purchase_return",
	)
	# Stock Out of materials used in production.
	_add_qty(
		by_code,
		_stock_entry_qty(
			filters,
			warehouse_names,
			"Manufacture",
			"s_warehouse",
			finished_only=False,
		),
		"raw_materials",
	)

	low_stock_map = _low_stock_map(list(by_code.keys()), warehouse_names)
	data = []
	for item_code, row in by_code.items():
		total_in = sum(flt(row[fieldname]) for fieldname in IN_FIELDS)
		total_out = sum(flt(row[fieldname]) for fieldname in OUT_FIELDS)
		current_stock = flt(row["opening_qty"]) + total_in - total_out
		low_stock = flt(low_stock_map.get(item_code, 0))

		if not show_all_items and not total_in and not total_out:
			continue

		if current_stock == 0 and low_stock == 0:
			stock_status = "No Stock"
		elif current_stock >= low_stock:
			stock_status = "Available"
		else:
			stock_status = "Low Stock"
		status_filter = filters.get("stock_status")
		if status_filter and status_filter != stock_status:
			continue

		row["total_in_qty"] = total_in
		row["total_out_qty"] = total_out
		row["current_stock"] = current_stock
		row["low_stock"] = low_stock
		row["stock_status"] = stock_status
		data.append(row)

	data = sort_rows_by_item_category(data, get_item_sort_map())
	return columns, data
