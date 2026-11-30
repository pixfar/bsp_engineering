// Copyright (c) 2026, Pixfar and contributors
// For license information, please see license.txt

frappe.query_reports["Item Wise Monthly Sales Report"] = {
	filters: [
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			default: frappe.datetime.year_start(),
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
			fieldname: "months",
			label: __("Months"),
			fieldtype: "MultiSelectList",
			get_data: function (txt) {
				const months = [
					"January",
					"February",
					"March",
					"April",
					"May",
					"June",
					"July",
					"August",
					"September",
					"October",
					"November",
					"December",
				].map((name) => ({ value: __(name), description: "" }));
				if (!txt) return months;
				const q = txt.toLowerCase();
				return months.filter((m) => m.value.toLowerCase().includes(q));
			},
		},
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			default: frappe.defaults.get_user_default("Company"),
		},
		{
			fieldname: "customer",
			label: __("Customer"),
			fieldtype: "Link",
			options: "Customer",
		},
		{
			fieldname: "customer_group",
			label: __("Customer Group"),
			fieldtype: "Link",
			options: "Customer Group",
		},
		{
			fieldname: "mode_of_payment",
			label: __("Mode of Payment"),
			fieldtype: "Link",
			options: "Mode of Payment",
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
			fieldname: "shortage_qty_filter",
			label: __("Shortage Quantity"),
			fieldtype: "Select",
			options: [
				{ value: "All", label: __("All") },
				{ value: "Greater than 0", label: __("Greater than 0") },
				{ value: "Equal to 0", label: __("Equal to 0") },
			],
			default: "All",
		},
		{
			fieldname: "over_qty_filter",
			label: __("Over Quantity"),
			fieldtype: "Select",
			options: [
				{ value: "All", label: __("All") },
				{ value: "Greater than 0", label: __("Greater than 0") },
				{ value: "Equal to 0", label: __("Equal to 0") },
			],
			default: "All",
		},
	].concat(bsp_engineering.report_zero_filters || []),

	formatter: function (value, row, column, data, default_formatter) {
		if (column.fieldname === "item_code" && data && data.item_code) {
			const code = frappe.utils.escape_html(data.item_code);
			return `<a href="/app/item/${encodeURIComponent(data.item_code)}" data-doctype="Item" data-name="${code}">${code}</a>`;
		}
		return default_formatter(value, row, column, data);
	},
};
