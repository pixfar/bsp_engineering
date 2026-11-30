// Copyright (c) 2026, Pixfar and contributors
// For license information, please see license.txt

frappe.query_reports["Warehouse Wise Daily Cash Summary Report"] = {
	filters: [
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			default: frappe.defaults.get_user_default("Company"),
			reqd: 1,
		},
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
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
			fieldname: "warehouse",
			label: __("Warehouse / Location"),
			fieldtype: "MultiSelectList",
			options: "Warehouse",
			get_data: function (txt) {
				const company = frappe.query_report.get_filter_value("company");
				return frappe.db.get_link_options("Warehouse", txt, {
					company: company,
					is_group: 0,
				});
			},
			description: __("Leave blank to show every warehouse"),
		},
	],

	formatter: function (value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (!data) return value;

		const money_fields = [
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
		];

		if (money_fields.includes(column.fieldname) && flt(data[column.fieldname]) < 0) {
			value = `<span style="color:#d1242f;font-weight:700;">${value}</span>`;
		}

		if (column.fieldname === "closing_cash_balance") {
			value = `<span style="font-weight:700;">${value}</span>`;
		}

		return value;
	},
};
