import frappe


def execute():
	corrections = {
		"بوكتا بلس ٥لتر منظم نمو": {"جركن 5لتر": 5000},
		"تركيبه عنكبوت": {"جركن 5لتر": 5000},
	}

	for item_code, factors in corrections.items():
		if not frappe.db.exists("Item", item_code):
			continue

		item = frappe.get_doc("Item", item_code)
		for row in item.uoms:
			if row.uom in factors:
				row.conversion_factor = factors[row.uom]
		item.save(ignore_permissions=True)
