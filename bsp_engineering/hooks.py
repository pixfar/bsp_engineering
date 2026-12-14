app_name = "bsp_engineering"
app_title = "BSP Engineering"
app_publisher = "Pixfar"
app_description = "A app for BSP Engineering Works"
app_email = "query@pixfar.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Custom CSS

app_include_css = [
    "/assets/bsp_engineering/css/theme.css?v=4",
    "bsp_report.bundle.css",
]
app_include_js = [
    "bsp_engineering.bundle.js",
    "/assets/bsp_engineering/js/user_permission_manager.js?v=8",
]

# Fixtures 

# Workspace is NOT a fixture on purpose.
# `bench --site all export-fixtures` overwrites shared fixture files per site;
# a site without "BSP Engineering" would write [] and break /desk/bsp-engineering.
# The page is shipped as a standard module workspace plus
# setup/ensure_bsp_workspace.py (after_migrate).
fixtures = [
    { "dt": "Custom Field" },
    { "dt": "Property Setter" },
    { "dt": "Client Script" },
    { "dt": "Print Format", "filters": [["name", "like", "BSP%"]] },
    { "dt": "Letter Head", "filters": [["name", "=", "BSP Letter Head"]] },
    { "dt": "Workflow State" },
    { "dt": "Workflow" },
    { "dt": "Role", "filters": [["name", "in", ["BSP Admin", "BSP Viewer"]]] },
    {
        "dt": "Role Profile",
        "filters": [["name", "in", ["Showroom User"]]],
    },
    {
        "dt": "Module Profile",
        "filters": [["name", "in", ["Showroom User"]]],
    },
    { "dt": "Custom DocPerm", "filters": [["role", "=", "BSP Viewer"]] },
    # BSP Viewer on standard ERPNext reports. A Custom Role replaces the
    # report's own roles, so each record lists ERPNext's roles plus BSP
    # Viewer - this keeps erpnext's report JSON untouched for updates.
    {
        "dt": "Custom Role",
        "filters": [
            [
                "report",
                "in",
                [
                    "Accounts Payable Summary",
                    "Accounts Receivable Summary",
                    "Customer Ledger Summary",
                    "Item-wise Purchase Register",
                    "Item-wise Sales Register",
                    "Profit and Loss Statement",
                    "Purchase Register",
                    "Sales Register",
                    "Stock Balance",
                    "Stock Ledger",
                ],
            ]
        ],
    },
]

# Each item in the list will be shown as an app in the apps page
add_to_apps_screen = [
	{
		"name": "bsp_engineering",
		"logo": "/assets/bsp_engineering/images/bsp-logo.jpg",
		"title": "BSP Engineering",
		"route": "/desk/bsp-engineering",
	}
]

after_migrate = [
	"bsp_engineering.setup.ensure_bsp_workspace.execute",
	"bsp_engineering.setup.ensure_bsp_sidebar.execute",
	"bsp_engineering.patches.v1_0.flatten_desktop_module_icons.execute",
]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/bsp_engineering/css/bsp_engineering.css"
# app_include_js = "/assets/bsp_engineering/js/bsp_engineering.js"

# include js, css files in header of web template
# web_include_css = "/assets/bsp_engineering/css/bsp_engineering.css"
# web_include_js = "/assets/bsp_engineering/js/bsp_engineering.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "bsp_engineering/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
page_js = {
	'print': 'public/js/bsp_print.js',
}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
doctype_js = {
	"Purchase Invoice": "public/js/purchase_invoice.js",
	"Sales Invoice": "public/js/sales_invoice.js",
	"Material Request": "public/js/material_request.js",
	"Delivery Note": "public/js/delivery_note.js",
	"Requisition": "bsp_engineering/doctype/requisition/requisition.js",
	"Material Transfer": "bsp_engineering/doctype/material_transfer/material_transfer.js",
	"Item": "public/js/item.js",
}
doctype_list_js = {
	"Purchase Invoice": "public/js/purchase_invoice_list.js",
	"Sales Invoice": "public/js/sales_invoice_list.js",
	"Requisition": "public/js/requisition_list.js",
	"Material Transfer": "public/js/material_transfer_list.js",
}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "bsp_engineering/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
jinja = {
	"methods": "bsp_engineering.utils.jinja_methods",
}

# Desk / POS boot payload (warehouse switcher eligibility, etc.)
extend_bootinfo = "bsp_engineering.boot.boot_session"

# Installation
# ------------

# before_install = "bsp_engineering.install.before_install"
# after_install = "bsp_engineering.install.after_install"
before_migrate = [
	'bsp_engineering.compat.erpnext_party.apply_compat_patches',
]

# Uninstallation
# ------------

# before_uninstall = "bsp_engineering.uninstall.before_uninstall"
# after_uninstall = "bsp_engineering.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "bsp_engineering.utils.before_app_install"
# after_app_install = "bsp_engineering.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "bsp_engineering.utils.before_app_uninstall"
# after_app_uninstall = "bsp_engineering.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "bsp_engineering.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

permission_query_conditions = {
	"Sales Invoice": "bsp_engineering.utils.invoice_permissions.get_sales_invoice_permission_query",
	"Purchase Invoice": "bsp_engineering.utils.invoice_permissions.get_purchase_invoice_permission_query",
	"Production Requirement": "bsp_engineering.bsp_engineering.doctype.production_requirement.production_requirement.get_permission_query_conditions",
}

has_permission = {
	"Sales Invoice": "bsp_engineering.utils.invoice_permissions.has_sales_invoice_permission",
	"Purchase Invoice": "bsp_engineering.utils.invoice_permissions.has_purchase_invoice_permission",
	"Production Requirement": "bsp_engineering.bsp_engineering.doctype.production_requirement.production_requirement.has_permission",
}

# DocType Class
# ---------------
# Override standard doctype classes

override_doctype_class = {
	'Production Plan': 'bsp_engineering.overrides.production_plan.ProductionPlan',
}

# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
	'*': {
		'on_update': 'bsp_engineering.doc_events.auto_submit.auto_submit_after_save',
	},
	'User': {
		'after_insert': (
			'bsp_engineering.doc_events.user.sync_pos_profile.after_insert'
		),
		'on_update': (
			'bsp_engineering.doc_events.user.sync_pos_profile.on_update'
		),
	},
	'Item': {
		'before_insert': 'bsp_engineering.doc_events.item.auto_item_code.set_auto_item_code',
		'before_validate': (
			'bsp_engineering.doc_events.item.auto_barcode.ensure_auto_barcode'
		),
		'after_insert': (
			'bsp_engineering.doc_events.item.auto_barcode.sync_item_barcode_image'
		),
		'on_update': (
			'bsp_engineering.doc_events.item.auto_barcode.sync_item_barcode_image'
		),
	},
	'Sales Invoice': {
		'validate': [
			'bsp_engineering.doc_events.sales_invoice.return_naming_series.enforce_return_naming_series',
			'bsp_engineering.doc_events.invoice.sync_line_warehouse.sync_line_warehouse_from_source',
		],
		'on_submit': [
			'bsp_engineering.doc_events.sales_invoice.create_payment.create_payment_entry_from_sales_invoice',
			'bsp_engineering.doc_events.invoice.restock_on_return.restock_sales_invoice_return',
		],
		'before_cancel': (
			'bsp_engineering.doc_events.invoice.cancel_linked_payments.cancel_linked_payment_entries'
		),
		'on_cancel': (
			'bsp_engineering.doc_events.sales_invoice.sync_workflow_on_cancel.sync_workflow_state_on_cancel'
		),
	},
	'POS Invoice': {
		'validate': (
			'bsp_engineering.doc_events.invoice.sync_line_warehouse'
			'.sync_line_warehouse_from_source'
		),
	},
	'Purchase Invoice': {
		'validate': (
			'bsp_engineering.doc_events.invoice.sync_line_warehouse'
			'.sync_line_warehouse_from_source'
		),
		'on_submit': [
			'bsp_engineering.doc_events.purchase_invoice.create_payment.create_payment_entry_from_purchase_invoice',
			'bsp_engineering.doc_events.purchase_invoice.update_delivery_status.update_delivery_status',
			'bsp_engineering.doc_events.invoice.restock_on_return.restock_purchase_invoice_return',
		],
		'on_update_after_submit': (
			'bsp_engineering.doc_events.purchase_invoice.update_delivery_status.update_delivery_status'
		),
		'before_cancel': (
			'bsp_engineering.doc_events.invoice.cancel_linked_payments.cancel_linked_payment_entries'
		),
	},
	'Expense Claim': {
		# Wired as before_cancel (same as Sales/Purchase Invoice above) rather
		# than called manually from expense_claims.py::cancel_expense_claim --
		# hrms's Payment Entry on_cancel hook re-saves this Expense Claim's
		# total_amount_reimbursed/status via a *fresh* frappe.get_doc() as a
		# side effect of cancelling the linked Payment Entry below, which bumps
		# its `modified` timestamp in the DB. Running the cascade before_cancel
		# keeps it inside doc.cancel()'s own lifecycle -- after Frappe's
		# check_if_latest() has already passed -- instead of running it against
		# an already-loaded, now-stale `doc` right before doc.cancel() is
		# called, which raised "Document has been modified after you have
		# opened it".
		'before_cancel': (
			'bsp_engineering.doc_events.invoice.cancel_linked_payments.cancel_linked_payment_entries'
		),
	},
	# 'Delivery Note': {
	# 	'on_submit': (
	# 		'bsp_engineering.doc_events.delivery_note.send_stock_notification.send_stock_notification_on_submit'
	# 	),
	# },
	'Stock Entry': {
		'after_insert': [
			'bsp_engineering.doc_events.stock_entry.update_requisition_status.sync_requisition_transfer_status',
		],
		'on_submit': [
			'bsp_engineering.doc_events.stock_entry.workflow_manufacture.apply_manufacture_workflow_state',
			'bsp_engineering.doc_events.stock_entry.update_requisition_status.sync_requisition_transfer_status',
		],
		'on_cancel': [
			'bsp_engineering.doc_events.stock_entry.update_requisition_status.sync_requisition_transfer_status',
		],
		'before_workflow_action': (
			'bsp_engineering.doc_events.stock_entry.workflow_guard.guard_confirm_receipt'
		),
	},
	'Production Plan': {
		'on_update': (
			'bsp_engineering.doc_events.production_plan.auto_workflow.on_update'
		),
		'on_submit': (
			'bsp_engineering.doc_events.production_plan.auto_workflow.on_submit'
		),
	},
	'Work Order': {
		'before_validate': (
			'bsp_engineering.doc_events.work_order.sync_source_warehouse.before_validate'
		),
		'validate': (
			'bsp_engineering.doc_events.work_order.sync_source_warehouse.validate'
		),
	},
	'Salary Slip': {
		# Stamp production date / wastage week onto molding Additional Salary rows
		# so earnings & deductions show Date next to repeated component names.
		'validate': (
			'bsp_engineering.doc_events.salary_slip.stamp_molding_dates.stamp_molding_dates'
		),
	},
}


# Scheduled Tasks
# ---------------

scheduler_events = {
	'cron': {
		'*/15 * * * *': [
			'bsp_engineering.utils.schedule_task.send_low_stock_alert_report'
		]
	}
}

# Testing
# -------

# before_tests = "bsp_engineering.install.before_tests"

# Overriding Methods
# ------------------------------
#
override_whitelisted_methods = {
	'frappe.desk.query_report.export_query': 'bsp_engineering.overrides.query_report.export_query',
	# POS Awesome-style Item search (Bangla digits, multi-word, ranked,
	# paginated) for every Item Link / filter / report in Desk - see
	# bsp_engineering/api/item_search.py.
	'frappe.desk.search.search_link': 'bsp_engineering.api.item_search.search_link',
	'erpnext.controllers.queries.item_query': 'bsp_engineering.api.item_search.item_query',
	'frappe.desk.reportview.get': 'bsp_engineering.api.item_search.reportview_get',
	'frappe.desk.reportview.get_count': 'bsp_engineering.api.item_search.reportview_get_count',
	'posawesome.posawesome.api.items.get_items': (
		'bsp_engineering.posawesome.overrides.get_items'
	),
	'posawesome.posawesome.api.items.get_items_details': (
		'bsp_engineering.posawesome.overrides.get_items_details'
	),
	'posawesome.posawesome.api.items.get_item_detail': (
		'bsp_engineering.posawesome.overrides.get_item_detail'
	),
	'posawesome.posawesome.api.items.get_delta_items': (
		'bsp_engineering.posawesome.overrides.get_delta_items'
	),
	'posawesome.posawesome.api.purchase_invoices.search_items': (
		'bsp_engineering.posawesome.overrides.search_items'
	),
	'posawesome.posawesome.api.utils.get_default_warehouse': (
		'bsp_engineering.posawesome.overrides.get_default_warehouse'
	),
	'posawesome.posawesome.api.utils.get_active_pos_profile': (
		'bsp_engineering.posawesome.profile.get_active_pos_profile'
	),
	'posawesome.posawesome.api.shifts.check_opening_shift': (
		'bsp_engineering.posawesome.profile.check_opening_shift'
	),
	'posawesome.posawesome.api.purchase_invoices.create_purchase_invoice': (
		'bsp_engineering.posawesome.overrides.create_purchase_invoice'
	),
	# Registered under the path the client actually calls
	# (posawesome.posawesome.api.invoices.update_invoice, a re-export of
	# invoice_processing.creation.update_invoice) - override_whitelisted_
	# methods matches the exact dotted string the client's frappe.call()
	# sends (see frappe.handler.py: cmd = frappe.override_whitelisted_
	# method(cmd), applied to the raw request method name before any
	# frappe.get_attr() resolution), not the function's own canonical
	# module path. This entry previously used the canonical
	# invoice_processing.creation path and, as a result, never actually
	# fired for a real client call - confirmed live via
	# frappe.override_whitelisted_method("posawesome.posawesome.api.
	# invoices.update_invoice") returning the string unchanged. That
	# meant _sync_payload_warehouse/_sync_result_warehouse's fix for a
	# real, confirmed bug (ERPNext's own Sales/POS Invoice
	# set_missing_values() -> set_pos_fields() unconditionally resets
	# every stock item's warehouse to the POS Profile's own default on
	# every save) was silent dead code - invisible for a normal user
	# selling from their own assigned warehouse (the reset is a no-op
	# there), but corrupting every sale a BSP Admin/System Manager made
	# after switching to a different warehouse, reported live as
	# "Insufficient stock" against the wrong (profile-default) warehouse
	# at Pay - see submit_invoice below for the other half of this fix.
	'posawesome.posawesome.api.invoices.update_invoice': (
		'bsp_engineering.posawesome.overrides.update_invoice'
	),
	# submit_invoice itself (the actual Pay-time call) never had this
	# protection at all, under any path - a draft's warehouse could be
	# saved correctly via update_invoice above and still get clobbered
	# right before the real stock validation/Stock Ledger Entries it
	# creates, since submit_invoice performs its own doc build from the
	# client's payload independently. See overrides.submit_invoice's own
	# docstring for the full detail.
	'posawesome.posawesome.api.invoices.submit_invoice': (
		'bsp_engineering.posawesome.overrides.submit_invoice'
	),
}
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
override_doctype_dashboards = {
	'Requisition': (
		'bsp_engineering.bsp_engineering.doctype.requisition'
		'.requisition_dashboard.get_data'
	),
	'BSP Daily Deposit': (
		'bsp_engineering.bsp_engineering.doctype.bsp_daily_deposit'
		'.bsp_daily_deposit_dashboard.get_data'
	),
}

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# Stock Balance in BSP item-category order (see overrides/stock_balance.py).
before_request = ["bsp_engineering.overrides.stock_balance.install"]
# after_request = ["bsp_engineering.utils.after_request"]

# Job Events
# ----------
before_job = ["bsp_engineering.overrides.stock_balance.install"]
# after_job = ["bsp_engineering.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"bsp_engineering.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

