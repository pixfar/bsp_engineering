// Copyright (c) 2026, Pixfar and contributors
// For license information, please see license.txt

frappe.query_reports["Products Movement Report"] = {
	filters: [
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			default: frappe.datetime.month_start(),
			reqd: 1,
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
			reqd: 1,
		},
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			default: frappe.defaults.get_user_default("Company"),
		},
		{
			fieldname: "warehouse",
			label: __("Warehouse"),
			fieldtype: "MultiSelectList",
			options: "Warehouse",
			get_data: function (txt) {
				const company = frappe.query_report.get_filter_value("company");
				const filters = { is_group: 0 };
				if (company) filters.company = company;
				return frappe.db.get_link_options("Warehouse", txt, filters);
			},
		},
		{
			fieldname: "brand",
			label: __("Brand"),
			fieldtype: "Link",
			options: "Brand",
		},
		{
			fieldname: "item_group",
			label: __("Item Group"),
			fieldtype: "MultiSelectList",
			options: "Item Group",
			get_data: (txt) => frappe.db.get_link_options("Item Group", txt),
		},
		{
			fieldname: "item_code",
			label: __("Item"),
			fieldtype: "MultiSelectList",
			options: "Item",
			get_data: (txt) => frappe.db.get_link_options("Item", txt),
		},
		{
			fieldname: "production_group",
			label: __("Production Group"),
			fieldtype: "MultiSelectList",
			options: "Production Group",
			get_data: (txt) => frappe.db.get_link_options("Production Group", txt),
		},
		{
			fieldname: "stock_status",
			label: __("Stock Status"),
			fieldtype: "Select",
			options: [
				{ value: "", label: __("All") },
				{ value: "Available", label: __("Available") },
				{ value: "Low Stock", label: __("Low Stock") },
				{ value: "No Stock", label: __("No Stock") },
			],
			default: "",
		},
		{
			fieldname: "show_all_items",
			label: __("Show All Items"),
			fieldtype: "Check",
			default: 0,
		},
	].concat(
		(bsp_engineering.report_zero_filters || []).filter(
			(f) => f.fieldname === "hide_zero_columns"
		)
	),

	formatter: function (value, row, column, data, default_formatter) {
		if (column.fieldname === "item_code" && data && data.item_code) {
			const code = frappe.utils.escape_html(data.item_code);
			return `<a href="/app/item/${encodeURIComponent(data.item_code)}" data-doctype="Item" data-name="${code}">${code}</a>`;
		}

		value = default_formatter(value, row, column, data);

		if (!data) return value;

		if (column.fieldname === "total_in_qty" || column.fieldname === "total_out_qty") {
			return `<span style="background:#dbeafe;padding:2px 6px;border-radius:3px;display:inline-block;">${value}</span>`;
		}
		const stockInFields = [
			"purchase_qty",
			"transfer_received",
			"material_receipt",
			"sales_return",
			"production",
		];
		const stockOutFields = [
			"sales_qty",
			"transfer_send",
			"material_issue",
			"purchase_return",
			"raw_materials",
		];
		if (stockInFields.includes(column.fieldname) && data[column.fieldname]) {
			return `<span style="background:#e0f2fe;padding:2px 6px;border-radius:3px;display:inline-block;">${value}</span>`;
		}
		if (stockOutFields.includes(column.fieldname) && data[column.fieldname]) {
			return `<span style="background:#ffedd5;padding:2px 6px;border-radius:3px;display:inline-block;">${value}</span>`;
		}
		if (column.fieldname === "current_stock") {
			return `<span style="background:#dcfce7;padding:2px 6px;border-radius:3px;display:inline-block;">${value}</span>`;
		}
		if (column.fieldname === "stock_status") {
			if (data.stock_status === "Available") {
				return `<span style="color:#16a34a;font-weight:700;">${frappe.utils.escape_html(
					data.stock_status
				)}</span>`;
			}
			if (data.stock_status === "Low Stock") {
				return `<span style="color:#ea580c;font-weight:700;">${frappe.utils.escape_html(
					data.stock_status
				)}</span>`;
			}
			if (data.stock_status === "No Stock") {
				return `<span style="color:#6b7280;font-weight:700;">${frappe.utils.escape_html(
					data.stock_status
				)}</span>`;
			}
		}
		return value;
	},
};
