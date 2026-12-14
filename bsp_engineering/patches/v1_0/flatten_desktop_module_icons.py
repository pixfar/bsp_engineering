import frappe

APP_FOLDERS_TO_FLATTEN = (
	"ERPNext",
	"Framework",
	"Frappe Framework",
	"Frappe HR",
	"Lending",
)

BSP_APP = "bsp_engineering"
BSP_ICON_LABEL = "BSP Engineering"
BSP_LOGO = "/assets/bsp_engineering/images/bsp-logo.jpg"
BSP_ROUTE = "/desk/bsp-engineering"


def _ensure_bsp_app_icon():
	"""Keep a visible top-level Desktop Icon for BSP Engineering (like POS Awesome).

	link_type stays External (Desktop Icon only allows External / Workspace
	Sidebar for App icons), but the relative /desk route must not open a new
	tab -- bsp_desk_icon.js retargets the rendered <a> to same-tab navigation.
	"""
	values = {
		"hidden": 0,
		"parent_icon": None,
		"link": BSP_ROUTE,
		"logo_url": BSP_LOGO,
		"link_type": "External",
		"icon_type": "App",
		"app": BSP_APP,
	}
	existing = frappe.db.exists("Desktop Icon", {"icon_type": "App", "app": BSP_APP})
	if existing:
		frappe.db.set_value(
			"Desktop Icon",
			existing,
			values,
			update_modified=False,
		)
		return

	if frappe.db.exists("Desktop Icon", BSP_ICON_LABEL):
		doc = frappe.get_doc("Desktop Icon", BSP_ICON_LABEL)
		doc.update(values)
		doc.save(ignore_permissions=True)
		return

	icon = frappe.new_doc("Desktop Icon")
	icon.label = BSP_ICON_LABEL
	icon.update(values)
	icon.insert(ignore_permissions=True, ignore_if_duplicate=True)


def _hide_my_workspace_from_bsp_desk():
	"""My Workspace / BSP were filed under Bsp Engineering, so they appeared
	in the BSP Engineering app sidebar. Detach them from that module and hide
	matching Desktop Icons so only BSP Engineering remains after migrate.

	Clearing `module` is required: `public=0` alone still lists the page for
	Workspace Managers, and a Bsp Engineering module keeps it in this app.
	"""
	if not frappe.db.exists("DocType", "Workspace"):
		return

	for name in ("My Workspace", "BSP"):
		if not frappe.db.exists("Workspace", name):
			continue
		frappe.db.set_value(
			"Workspace",
			name,
			{
				"module": None,
				"is_hidden": 1,
				"public": 0,
			},
			update_modified=False,
		)

	if frappe.db.exists("DocType", "Desktop Icon"):
		for label in ("My Workspace", "BSP"):
			if frappe.db.exists("Desktop Icon", label):
				frappe.db.set_value(
					"Desktop Icon",
					label,
					{"hidden": 1},
					update_modified=False,
				)


def execute():
	"""Show module icons directly on /desk instead of grouping them under
	app folders (ERPNext, Framework, Frappe Framework, Frappe HR, Lending).

	Keeps standalone app icons (BSP Engineering, POS Awesome) visible and
	preserves nested module sub-icons (e.g. Banking under Accounting).
	"""
	if not frappe.db.exists("DocType", "Desktop Icon"):
		return

	# Ensure Desktop Settings uses Desktop Icons mode.
	if frappe.db.exists("DocType", "Desktop Settings"):
		ds = frappe.get_single("Desktop Settings")
		if ds.get("desktop_page") != "Desktop Icons":
			ds.desktop_page = "Desktop Icons"
			ds.save(ignore_permissions=True)

	# Seed icons if table is empty.
	if not frappe.db.count("Desktop Icon"):
		from frappe.desk.doctype.desktop_settings.desktop_settings import (
			seed_desktop_icons,
		)

		seed_desktop_icons()

	# Promote module icons out of the app folders to top-level /desk.
	frappe.db.sql(
		"""
		UPDATE `tabDesktop Icon`
		SET parent_icon = NULL
		WHERE icon_type = 'Link'
		  AND parent_icon IN %(folders)s
		""",
		{"folders": APP_FOLDERS_TO_FLATTEN},
	)

	# Hide the now-empty app folder icons.
	frappe.db.sql(
		"""
		UPDATE `tabDesktop Icon`
		SET hidden = 1
		WHERE icon_type = 'App'
		  AND name IN %(folders)s
		""",
		{"folders": APP_FOLDERS_TO_FLATTEN},
	)

	_ensure_bsp_app_icon()
	_hide_my_workspace_from_bsp_desk()

	# Clear per-user Desktop Layout so the new top-level grid takes effect.
	if frappe.db.exists("DocType", "Desktop Layout"):
		frappe.db.sql("DELETE FROM `tabDesktop Layout`")

	frappe.db.commit()
	frappe.clear_cache()
