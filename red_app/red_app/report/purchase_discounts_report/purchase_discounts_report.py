import frappe
from frappe import _


def execute(filters=None):
	filters = frappe._dict(filters or {})
	conditions, values = get_conditions(filters)
	group_by = filters.get("group_by") or "Detail"
	if group_by == "Supplier":
		columns = supplier_columns()
		select = """
			r.supplier, r.currency, COUNT(DISTINCT r.purchase_invoice) AS invoice_count,
			SUM(r.original_amount) AS original_amount,
			SUM(r.discount_amount) AS discount_amount,
			SUM(r.net_amount) AS net_amount
		"""
		group_clause = "GROUP BY r.supplier, r.currency"
		order_clause = "ORDER BY discount_amount DESC"
	elif group_by == "Item":
		columns = item_columns()
		select = """
			r.item_code, r.item_name, r.currency, SUM(r.quantity) AS quantity,
			SUM(r.original_amount) AS original_amount,
			SUM(r.discount_amount) AS discount_amount,
			SUM(r.net_amount) AS net_amount
		"""
		group_clause = "GROUP BY r.item_code, r.item_name, r.currency"
		order_clause = "ORDER BY discount_amount DESC"
	else:
		columns = detail_columns()
		select = """
			r.posting_date, r.purchase_invoice, r.supplier, r.item_code, r.item_name,
			r.warehouse, r.currency, r.quantity, r.original_unit_rate,
			r.original_amount, r.discount_type, r.discount_percentage,
			r.discount_amount, r.net_amount, r.effective_unit_cost
		"""
		group_clause = ""
		order_clause = "ORDER BY r.posting_date DESC, r.purchase_invoice DESC, r.source_row_idx"

	data = frappe.db.sql(
		f"""
		SELECT {select}
		FROM `tabPurchase Discount Register` r
		INNER JOIN `tabPurchase Invoice` pi ON pi.name = r.purchase_invoice
		INNER JOIN `tabItem` item ON item.name = r.item_code
		WHERE pi.docstatus = 1 AND r.status = 'Submitted' {conditions}
		{group_clause}
		{order_clause}
		""",
		values,
		as_dict=True,
	)
	return columns, data


def get_conditions(filters):
	conditions = []
	values = {}
	for fieldname, column in (
		("company", "r.company"),
		("supplier", "r.supplier"),
		("item_code", "r.item_code"),
		("warehouse", "r.warehouse"),
		("currency", "r.currency"),
	):
		if filters.get(fieldname):
			conditions.append(f"{column} = %({fieldname})s")
			values[fieldname] = filters.get(fieldname)
	if filters.get("item_group"):
		conditions.append("item.item_group = %(item_group)s")
		values["item_group"] = filters.get("item_group")
	if filters.get("from_date"):
		conditions.append("r.posting_date >= %(from_date)s")
		values["from_date"] = filters.get("from_date")
	if filters.get("to_date"):
		conditions.append("r.posting_date <= %(to_date)s")
		values["to_date"] = filters.get("to_date")
	return (" AND " + " AND ".join(conditions)) if conditions else "", values


def currency_column(label, fieldname):
	return {"label": _(label), "fieldname": fieldname, "fieldtype": "Currency", "options": "currency", "width": 140}


def detail_columns():
	return [
		{"label": _("Posting Date"), "fieldname": "posting_date", "fieldtype": "Date", "width": 105},
		{"label": _("Purchase Invoice"), "fieldname": "purchase_invoice", "fieldtype": "Link", "options": "Purchase Invoice", "width": 160},
		{"label": _("Supplier"), "fieldname": "supplier", "fieldtype": "Link", "options": "Supplier", "width": 160},
		{"label": _("Item Code"), "fieldname": "item_code", "fieldtype": "Link", "options": "Item", "width": 140},
		{"label": _("Item Name"), "fieldname": "item_name", "fieldtype": "Data", "width": 180},
		{"label": _("Warehouse"), "fieldname": "warehouse", "fieldtype": "Link", "options": "Warehouse", "width": 150},
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "width": 85},
		{"label": _("Quantity"), "fieldname": "quantity", "fieldtype": "Float", "width": 90},
		currency_column("Original Unit Rate", "original_unit_rate"),
		currency_column("Original Amount", "original_amount"),
		{"label": _("Discount Type"), "fieldname": "discount_type", "fieldtype": "Data", "width": 115},
		{"label": _("Discount Percentage"), "fieldname": "discount_percentage", "fieldtype": "Percent", "width": 120},
		currency_column("Discount Amount", "discount_amount"),
		currency_column("Net Amount", "net_amount"),
		currency_column("Effective Unit Cost", "effective_unit_cost"),
	]


def supplier_columns():
	return [
		{"label": _("Supplier"), "fieldname": "supplier", "fieldtype": "Link", "options": "Supplier", "width": 220},
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "width": 90},
		{"label": _("Invoice Count"), "fieldname": "invoice_count", "fieldtype": "Int", "width": 100},
		currency_column("Original Amount", "original_amount"),
		currency_column("Discount Amount", "discount_amount"),
		currency_column("Net Amount", "net_amount"),
	]


def item_columns():
	return [
		{"label": _("Item Code"), "fieldname": "item_code", "fieldtype": "Link", "options": "Item", "width": 170},
		{"label": _("Item Name"), "fieldname": "item_name", "fieldtype": "Data", "width": 220},
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "width": 90},
		{"label": _("Quantity"), "fieldname": "quantity", "fieldtype": "Float", "width": 100},
		currency_column("Original Amount", "original_amount"),
		currency_column("Discount Amount", "discount_amount"),
		currency_column("Net Amount", "net_amount"),
	]
