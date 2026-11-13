import frappe
from frappe.utils import flt


PRICE_FIELDS = {
	"سعر الشراء": ("custom_buying_price", 1, 0),
	"سعر البيع": ("custom_selling_price", 0, 1),
	"سعر الجملة": ("custom_wholesale_price", 0, 1),
	"سعر نصف الجملة": ("custom_half_wholesale_price", 0, 1),
}


def normalize_uom(uom):
	if uom in {"سم", "جم", "كجم", "لتر", "قطعة", "Nos", "Piece"}:
		return uom
	if uom.startswith("جركن"):
		return "جركن"
	if uom.startswith("شيكارة"):
		return "شيكارة"
	if uom.startswith("كيس"):
		return "كيس"
	if uom.startswith("قرص"):
		return "قرص"
	if uom.startswith(("عبوة", "تذكرة", "بستله", "بستلة")):
		return "عبوة"
	return uom


def ensure_uom(uom_name):
	if frappe.db.exists("UOM", uom_name):
		return

	uom = frappe.new_doc("UOM")
	uom.uom_name = uom_name
	uom.enabled = 1
	uom.must_be_whole_number = 1
	uom.insert(ignore_permissions=True)


def execute():
	for uom_name in ("عبوة", "جركن", "شيكارة", "كيس", "قرص"):
		ensure_uom(uom_name)

	updated = 0
	skipped = []
	for item_code in frappe.get_all("Item", pluck="name"):
		item = frappe.get_doc("Item", item_code)
		old_stock_uom = item.stock_uom
		old_rows = [
			{"uom": row.uom, "conversion_factor": flt(row.conversion_factor)}
			for row in item.uoms
		]
		new_stock_uom = normalize_uom(old_stock_uom)
		new_rows = [
			{"uom": normalize_uom(row["uom"]), "conversion_factor": row["conversion_factor"]}
			for row in old_rows
		]
		if old_stock_uom == new_stock_uom and all(
			old["uom"] == new["uom"] for old, new in zip(old_rows, new_rows)
		):
			continue

		if len({row["uom"] for row in new_rows}) != len(new_rows):
			frappe.throw(f"UOM normalization collision for Item {item_code}")

		if old_stock_uom != new_stock_uom:
			if frappe.db.count(
				"Stock Ledger Entry", {"item_code": item_code, "is_cancelled": 0}
			) or frappe.db.sql(
				"select name from `tabBin` where item_code=%s and abs(actual_qty)>0.000001 limit 1",
				(item_code,),
			):
				skipped.append(item_code)
				continue

		factor_by_old_uom = {row["uom"]: row["conversion_factor"] for row in old_rows}
		factor_by_old_uom.setdefault(old_stock_uom, 1)
		factor_by_new_uom = {row["uom"]: row["conversion_factor"] for row in new_rows}
		factor_by_new_uom.setdefault(new_stock_uom, 1)

		for price in frappe.get_all(
			"Item Price",
			filters={"item_code": item_code},
			fields=["name", "uom", "price_list"],
		):
			if price.uom in factor_by_old_uom:
				factor = factor_by_old_uom[price.uom]
			elif price.uom in factor_by_new_uom:
				factor = factor_by_new_uom[price.uom]
			else:
				continue
			fieldname = PRICE_FIELDS.get(price.price_list, (None, None, None))[0]
			if not fieldname:
				continue
			base_rate = item.get(fieldname)
			if base_rate in (None, ""):
				continue
			currency = frappe.db.get_value("Price List", price.price_list, "currency")
			frappe.db.set_value(
				"Item Price",
				price.name,
				{
					"uom": normalize_uom(price.uom),
					"price_list_rate": flt(base_rate) * factor,
					"currency": currency,
				},
				update_modified=True,
			)

		item.stock_uom = new_stock_uom
		item.save(ignore_permissions=True)
		item.set("uoms", [])
		for row in new_rows:
			item.append("uoms", row)
		item.save(ignore_permissions=True)
		updated += 1

	frappe.db.commit()
	if skipped:
		frappe.log_error(
			message="Skipped Item UOM normalization because active stock exists: " + ", ".join(skipped),
			title="Item UOM normalization skipped",
		)
