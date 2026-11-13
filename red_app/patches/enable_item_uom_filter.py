import frappe


def execute():
	"""Restrict transaction UOM choices to the selected item's configured UOMs."""
	frappe.db.set_single_value(
		"Stock Settings",
		"allow_uom_with_conversion_rate_defined_in_item",
		1,
	)
