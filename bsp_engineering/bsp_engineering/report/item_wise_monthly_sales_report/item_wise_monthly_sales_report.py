# Copyright (c) 2026, Pixfar and contributors
# For license information, please see license.txt

import calendar

import frappe
from frappe import _
from frappe.query_builder import DocType
from frappe.query_builder.functions import Coalesce, Sum
from frappe.utils import flt, getdate

from bsp_engineering.utils.item_warehouse_matrix import (
	date_range,
	get_matrix_warehouses,
	hide_zero_flags,
	restrict_items,
)

MONTHS = list(range(1, 13))
MONTH_LABELS = [calendar.month_name[m] for m in MONTHS]


def _month_field(month_no, suffix):
	return f"m{month_no:02d}_{suffix}"


def _columns():
	columns = [
		{
			"label": _("Item Code"),
			"fieldname": "item_code",
			"fieldtype": "Link",
			"options": "Item",
			"width": 140,
		},
		{"label": _("Item Name"), "fieldname": "item_name", "fieldtype": "Data", "width": 220},
		{
			"label": _("Item Group"),
			"fieldname": "item_group",
			"fieldtype": "Link",
			"options": "Item Group",
			"width": 160,
		},
	]
	for month_no, month_label in zip(MONTHS, MONTH_LABELS):
		columns.append(
			{
				"label": _("{0} Qty").format(_(month_label)),
				"fieldname": _month_field(month_no, "qty"),
				"fieldtype": "Float",
				"width": 110,
			}
		)
		columns.append(
			{
				"label": _("{0} Value").format(_(month_label)),
				"fieldname": _month_field(month_no, "value"),
				"fieldtype": "Currency",
				"width": 130,
			}
		)
	columns.extend(
		[
			{"label": _("Average Qty / Month"), "fieldname": "avg_qty", "fieldtype": "Float", "width": 130},
			{"label": _("Average Value / Month"), "fieldname": "avg_value", "fieldtype": "Currency", "width": 150},
			{"label": _("Highest"), "fieldname": "highest", "fieldtype": "Float", "width": 110},
			{"label": _("Current Stock"), "fieldname": "current_stock", "fieldtype": "Float", "width": 120},
			{"label": _("Shortage Quantity"), "fieldname": "shortage_qty", "fieldtype": "Float", "width": 140},
			{"label": _("Over Quantity"), "fieldname": "over_qty", "fieldtype": "Float", "width": 120},
		]
	)
	return columns


def _filtered_items(filters, include_zero_rows):
	item = DocType("Item")
	query = (
		frappe.qb.from_(item)
		.select(item.name.as_("item_code"), item.item_name, item.item_group)
		.where(item.disabled == 0)
	)
	query = restrict_items(query, item, filters)
	rows = query.run(as_dict=True)
	if include_zero_rows:
		return rows
	return []


def _monthly_sales(filters, warehouse_names):
	invoice = DocType("Sales Invoice")
	line = DocType("Sales Invoice Item")
	item = DocType("Item")

	from_date, to_date = date_range(filters)
	query = (
		frappe.qb.from_(invoice)
		.inner_join(line)
		.on(line.parent == invoice.name)
		.inner_join(item)
		.on(item.name == line.item_code)
		.select(
			item.name.as_("item_code"),
			item.item_name,
			item.item_group,
			invoice.posting_date.as_("posting_date"),
			Sum(Coalesce(line.qty, 0)).as_("qty"),
			Sum(Coalesce(line.base_net_amount, 0)).as_("value"),
		)
		.where(invoice.docstatus == 1)
		.where(Coalesce(invoice.is_return, 0) == 0)
		.where(invoice.posting_date[from_date:to_date])
		.where(line.warehouse.isin(warehouse_names))
		.groupby(item.name, item.item_name, item.item_group, invoice.posting_date)
	)
	if filters.get("company"):
		query = query.where(invoice.company == filters.get("company"))
	if filters.get("customer"):
		query = query.where(invoice.customer == filters.get("customer"))
	if filters.get("customer_group"):
		query = query.where(invoice.customer_group == filters.get("customer_group"))
	if filters.get("mode_of_payment"):
		payment = DocType("Sales Invoice Payment")
		query = query.where(
			invoice.name.isin(
				frappe.qb.from_(payment)
				.select(payment.parent)
				.where(payment.parent == invoice.name)
				.where(payment.mode_of_payment == filters.get("mode_of_payment"))
			)
		)
	query = restrict_items(query, item, filters)
	return query.run(as_dict=True)


def _current_stock_map(item_codes, warehouse_names):
	if not item_codes or not warehouse_names:
		return {}
	bin_dt = DocType("Bin")
	rows = (
		frappe.qb.from_(bin_dt)
		.select(bin_dt.item_code, Sum(Coalesce(bin_dt.actual_qty, 0)).as_("qty"))
		.where(bin_dt.item_code.isin(item_codes))
		.where(bin_dt.warehouse.isin(warehouse_names))
		.groupby(bin_dt.item_code)
	).run(as_dict=True)
	return {row.item_code: flt(row.qty) for row in rows}


def execute(filters=None):
	filters = frappe._dict(filters or {})
	from_date, to_date = date_range(filters)
	if from_date.year != to_date.year:
		frappe.throw(_("Item Wise Monthly Sales Report supports one calendar year at a time."))

	columns = _columns()
	warehouses = get_matrix_warehouses(filters)
	warehouse_names = [row.name for row in warehouses]
	if not warehouse_names:
		return columns, []

	_hide_zero_columns, hide_zero_rows = hide_zero_flags(filters)
	include_zero_rows = not hide_zero_rows
	base_items = _filtered_items(filters, include_zero_rows)
	by_code = {row["item_code"]: {**row} for row in base_items}

	for row in by_code.values():
		for month_no in MONTHS:
			row[_month_field(month_no, "qty")] = 0.0
			row[_month_field(month_no, "value")] = 0.0

	monthly_rows = _monthly_sales(filters, warehouse_names)
	for entry in monthly_rows:
		item_code = entry.get("item_code")
		if not item_code:
			continue
		row = by_code.setdefault(
			item_code,
			{
				"item_code": item_code,
				"item_name": entry.get("item_name"),
				"item_group": entry.get("item_group"),
			},
		)
		for month_no in MONTHS:
			row.setdefault(_month_field(month_no, "qty"), 0.0)
			row.setdefault(_month_field(month_no, "value"), 0.0)
		month_no = getdate(entry.get("posting_date")).month
		row[_month_field(month_no, "qty")] = flt(row.get(_month_field(month_no, "qty"))) + flt(entry.get("qty"))
		row[_month_field(month_no, "value")] = flt(row.get(_month_field(month_no, "value"))) + flt(entry.get("value"))

	stock_map = _current_stock_map(list(by_code.keys()), warehouse_names)
	selected_months = list(range(from_date.month, to_date.month + 1))
	month_divisor = float(len(selected_months) or 1)
	data = []
	for item_code in sorted(by_code, key=lambda code: str(code or "").casefold()):
		row = by_code[item_code]
		qty_values = [flt(row.get(_month_field(month_no, "qty"))) for month_no in MONTHS]
		value_values = [flt(row.get(_month_field(month_no, "value"))) for month_no in MONTHS]
		selected_qty_values = [flt(row.get(_month_field(month_no, "qty"))) for month_no in selected_months]
		selected_value_values = [flt(row.get(_month_field(month_no, "value"))) for month_no in selected_months]
		if hide_zero_rows and not any(qty_values) and not any(value_values):
			continue
		highest = max(selected_qty_values) if selected_qty_values else 0.0
		current_stock = flt(stock_map.get(item_code, 0))
		row["avg_qty"] = sum(selected_qty_values) / month_divisor
		row["avg_value"] = sum(selected_value_values) / month_divisor
		row["highest"] = highest
		row["current_stock"] = current_stock
		row["shortage_qty"] = max(0.0, highest - current_stock)
		row["over_qty"] = max(0.0, current_stock - highest)
		data.append(row)

	return columns, data
