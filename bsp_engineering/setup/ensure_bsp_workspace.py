import json
import os

import frappe

WORKSPACE_NAME = "BSP Engineering"
MODULE = "Bsp Engineering"


def _seed_paths():
	"""Canonical copies that export-fixtures must not be the only source of."""
	app_path = frappe.get_app_path("bsp_engineering")
	return [
		os.path.join(app_path, "setup", "bsp_engineering_workspace.json"),
		os.path.join(
			app_path,
			"bsp_engineering",
			"workspace",
			"bsp_engineering",
			"bsp_engineering.json",
		),
		os.path.join(app_path, "fixtures", "workspace.json"),
	]


def _load_workspace_dict():
	for path in _seed_paths():
		if not os.path.exists(path):
			continue
		with open(path) as f:
			data = json.load(f)
		if isinstance(data, list):
			for row in data:
				if row.get("name") == WORKSPACE_NAME:
					return row, path
			if data and data[0].get("doctype") == "Workspace":
				return data[0], path
		elif isinstance(data, dict) and data.get("doctype") == "Workspace":
			return data, path
	return None, None


def _normalize(doc_dict):
	doc_dict = dict(doc_dict)
	doc_dict["doctype"] = "Workspace"
	doc_dict["name"] = WORKSPACE_NAME
	doc_dict["title"] = WORKSPACE_NAME
	doc_dict["label"] = WORKSPACE_NAME
	doc_dict["module"] = MODULE
	doc_dict["public"] = 1
	doc_dict["is_hidden"] = 0
	doc_dict["standard"] = 1
	doc_dict["for_user"] = ""
	# Drop system fields so insert/update stays clean.
	for key in (
		"creation",
		"modified",
		"modified_by",
		"owner",
		"idx",
		"docstatus",
	):
		doc_dict.pop(key, None)
	return doc_dict


def _workspace_is_healthy():
	if not frappe.db.exists("Workspace", WORKSPACE_NAME):
		return False
	row = frappe.db.get_value(
		"Workspace",
		WORKSPACE_NAME,
		["public", "is_hidden", "module"],
		as_dict=True,
	)
	return bool(
		row
		and row.public
		and not row.is_hidden
		and row.module == MODULE
	)


def _repair_fixture_file(doc_dict):
	"""If export-fixtures --site all wiped workspace.json, restore it from seed."""
	fixture_path = frappe.get_app_path("bsp_engineering", "fixtures", "workspace.json")
	os.makedirs(os.path.dirname(fixture_path), exist_ok=True)
	needs_repair = True
	if os.path.exists(fixture_path):
		try:
			with open(fixture_path) as f:
				data = json.load(f)
			if isinstance(data, list) and any(
				row.get("name") == WORKSPACE_NAME for row in data
			):
				needs_repair = False
		except Exception:
			needs_repair = True
	if needs_repair:
		with open(fixture_path, "w") as f:
			json.dump([doc_dict], f, indent=1, ensure_ascii=False)
			f.write("\n")


def ensure_bsp_engineering_workspace():
	"""Guarantee /desk/bsp-engineering exists after migrate / fixture sync.

	export-fixtures --site all can overwrite fixtures/workspace.json with []
	when another site lacks the workspace. standard=1 workspaces without a
	module JSON can also be removed on migrate. This seed + module JSON keeps
	the page available.
	"""
	raw, source = _load_workspace_dict()
	if not raw:
		frappe.log_error(
			title="BSP Engineering workspace seed missing",
			message="No bsp_engineering workspace seed/fixture found",
		)
		return

	doc_dict = _normalize(raw)
	_repair_fixture_file(doc_dict)

	if _workspace_is_healthy():
		return

	from frappe.modules.import_file import import_doc

	# Prefer importing the module JSON path when present (standard sync shape).
	module_json = _seed_paths()[1]
	if os.path.exists(module_json):
		import_doc(module_json)
	else:
		# Fall back to creating from the in-memory dict.
		if frappe.db.exists("Workspace", WORKSPACE_NAME):
			existing = frappe.get_doc("Workspace", WORKSPACE_NAME)
			existing.update(doc_dict)
			existing.save(ignore_permissions=True)
		else:
			frappe.get_doc(doc_dict).insert(ignore_permissions=True)

	# Force visibility flags even if import left them wrong.
	if frappe.db.exists("Workspace", WORKSPACE_NAME):
		frappe.db.set_value(
			"Workspace",
			WORKSPACE_NAME,
			{
				"public": 1,
				"is_hidden": 0,
				"module": MODULE,
				"standard": 1,
			},
			update_modified=False,
		)

	frappe.clear_cache()


def execute():
	ensure_bsp_engineering_workspace()
