import frappe

APP_FOLDERS_TO_FLATTEN = (
	"ERPNext",
	"Framework",
	"Frappe Framework",
	"Frappe HR",
	"Lending",
)


def execute():
	"""Show module icons directly on /desk instead of grouping them under
	app folders (ERPNext, Framework, Frappe Framework, Frappe HR, Lending).

	Keeps standalone app icons (Bsp Engineering, POS Awesome) visible and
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
		from frappe.desk.doctype.desktop_settings.desktop_settings import seed_desktop_icons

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

	# Clear per-user Desktop Layout so the new top-level grid takes effect.
	if frappe.db.exists("DocType", "Desktop Layout"):
		frappe.db.sql("DELETE FROM `tabDesktop Layout`")

	frappe.db.commit()
	frappe.clear_cache()
