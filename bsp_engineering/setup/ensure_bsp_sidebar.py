import json
import os

import frappe

SIDEBAR_NAME = "Bsp Engineering"
MODULE = "Bsp Engineering"


def _seed_path():
	return os.path.join(
		frappe.get_app_path("bsp_engineering"),
		"bsp_engineering",
		"sidebar",
		"bsp_engineering",
		"bsp_engineering.json",
	)


def _load_seed():
	path = _seed_path()
	if not os.path.exists(path):
		return None, path
	with open(path) as f:
		return json.load(f), path


def _sync_sidebar_from_seed(doc_dict):
	doc_dict = dict(doc_dict)
	doc_dict["doctype"] = "Sidebar"
	doc_dict["name"] = SIDEBAR_NAME
	doc_dict["title"] = SIDEBAR_NAME
	doc_dict["module"] = MODULE
	doc_dict["app"] = "bsp_engineering"
	doc_dict["standard"] = 1
	for key in ("creation", "modified", "modified_by", "owner", "idx", "docstatus"):
		doc_dict.pop(key, None)

	# Import path skips developer_mode / export side effects.
	frappe.flags.in_import = True
	try:
		if frappe.db.exists("Sidebar", SIDEBAR_NAME):
			doc = frappe.get_doc("Sidebar", SIDEBAR_NAME)
			doc.update(
				{
					"header_icon": doc_dict.get("header_icon") or doc.header_icon,
					"module": MODULE,
					"app": "bsp_engineering",
					"standard": 1,
				}
			)
			doc.set("items", doc_dict.get("items") or [])
			doc.save(ignore_permissions=True)
		else:
			frappe.get_doc(doc_dict).insert(ignore_permissions=True, ignore_links=True)
	finally:
		frappe.flags.in_import = False


def ensure_bsp_engineering_sidebar():
	"""Ship grouped left-nav sections for /desk/bsp-engineering.

	Without a Sidebar document Frappe computes one flat \"Reports\" section.
	The seed mirrors Posawesome report groups as collapsible Section Breaks.
	"""
	raw, path = _load_seed()
	if not raw:
		frappe.log_error(
			title="BSP Engineering sidebar seed missing",
			message=f"Expected sidebar seed at {path}",
		)
		return

	_sync_sidebar_from_seed(raw)
	frappe.clear_cache()


def execute():
	ensure_bsp_engineering_sidebar()
