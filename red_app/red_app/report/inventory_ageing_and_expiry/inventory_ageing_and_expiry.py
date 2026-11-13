from collections import defaultdict

import frappe
from frappe import _
from frappe.utils import cint, date_diff, flt, getdate, today
from frappe.utils.nestedset import get_descendants_of

from erpnext.stock.report.stock_ageing.stock_ageing import (
	BATCH_SLOT_BATCH_INDEX,
	BATCH_SLOT_DATE_INDEX,
	BATCH_SLOT_QTY_INDEX,
	FIFOSlots,
	get_age_ranges,
	is_batch_slot,
)
from erpnext.stock.utils import is_reposting_item_valuation_in_progress


EXPIRED = "\u0645\u0646\u062a\u0647\u064a"
DUE_SOON = "\u0642\u0631\u064a\u0628 \u0627\u0644\u0627\u0646\u062a\u0647\u0627\u0621"
VALID = "\u0633\u0627\u0631\u064a"
NO_EXPIRY = "\u0628\u062f\u0648\u0646 \u062a\u0627\u0631\u064a\u062e \u0635\u0644\u0627\u062d\u064a\u0629"
NO_BATCH = "\u0628\u062f\u0648\u0646 \u0631\u0642\u0645 \u062f\u0641\u0639\u0629"
NO_BATCH_DATA = "\u0628\u064a\u0627\u0646\u0627\u062a \u062f\u0641\u0639\u0629 \u0646\u0627\u0642\u0635\u0629"
TRACKING_DISABLED = "\u062a\u062a\u0628\u0639 \u0627\u0644\u0644\u0648\u0637 \u063a\u064a\u0631 \u0645\u0641\u0639\u0644"
NOT_APPLICABLE = "\u063a\u064a\u0631 \u0645\u0646\u0637\u0628\u0642"
ALL_STATUSES = "\u0627\u0644\u0643\u0644"


def execute(filters=None):
	filters = frappe._dict(filters or {})
	if not filters.get("company"):
		frappe.throw(_("Please select a company."))

	filters.as_on_date = getdate(filters.get("as_on_date") or today())
	filters.to_date = str(filters.as_on_date)
	filters.show_warehouse_wise_stock = 1
	age_ranges = [cint(value) for value in get_age_ranges(filters.get("age_ranges") or "30, 60, 90")]
	if not age_ranges:
		age_ranges = [30, 60, 90]
	filters.ranges = age_ranges
	filters.expiry_warning_days = max(cint(filters.get("expiry_warning_days") or 90), 0)

	columns = get_columns(age_ranges)
	item_codes = get_item_codes_for_filter(filters)
	if item_codes == []:
		return columns, []
	if item_codes is not None:
		filters.item_code = item_codes

	is_reposting_item_valuation_in_progress()
	item_details = FIFOSlots(filters).generate()
	batch_names = get_batch_names(item_details)
	batch_details = get_batch_details(batch_names)
	expiry_items = get_expiry_items(item_details)
	data = build_rows(filters, item_details, batch_details, age_ranges, expiry_items)
	chart = get_ageing_chart(data, age_ranges)
	return columns, data, None, chart


def get_item_codes_for_filter(filters):
	if not filters.get("item_group"):
		return None

	groups = get_descendants_of("Item Group", filters.item_group, ignore_permissions=True)
	groups.append(filters.item_group)
	items = frappe.get_all(
		"Item", filters={"item_group": ("in", groups)}, pluck="name", order_by="name"
	)
	if filters.get("item_code"):
		return [filters.item_code] if filters.item_code in items else []
	return items


def get_batch_names(item_details):
	names = set()
	for item_dict in item_details.values():
		for slot in item_dict.get("fifo_queue", []):
			if is_batch_slot(slot) and slot[BATCH_SLOT_BATCH_INDEX]:
				names.add(str(slot[BATCH_SLOT_BATCH_INDEX]))
	return sorted(names)


def get_batch_details(batch_names):
	if not batch_names:
		return {}

	batches = frappe.get_all(
		"Batch",
		filters={"name": ("in", batch_names)},
		fields=["name", "item", "expiry_date"],
	)
	return {batch.name.casefold(): batch for batch in batches}


def get_expiry_items(item_details):
	item_codes = [item_dict["details"].name for item_dict in item_details.values()]
	if not item_codes:
		return set()
	return set(
		frappe.get_all(
			"Item",
			filters={"name": ("in", item_codes), "has_expiry_date": 1},
			pluck="name",
		)
	)


def get_columns(age_ranges):
	columns = [
		{"label": "\u0627\u0644\u0635\u0646\u0641", "fieldname": "item_code", "fieldtype": "Link", "options": "Item", "width": 170},
		{"label": "\u0627\u0633\u0645 \u0627\u0644\u0635\u0646\u0641", "fieldname": "item_name", "fieldtype": "Data", "width": 180},
		{"label": "\u0627\u0644\u0645\u062e\u0632\u0646", "fieldname": "warehouse", "fieldtype": "Link", "options": "Warehouse", "width": 170},
		{"label": "\u0631\u0642\u0645 \u0627\u0644\u0644\u0648\u0637", "fieldname": "batch_no", "fieldtype": "Link", "options": "Batch", "width": 150},
		{"label": "\u062a\u0627\u0631\u064a\u062e \u0627\u0644\u0635\u0644\u0627\u062d\u064a\u0629", "fieldname": "expiry_date", "fieldtype": "Date", "width": 125},
		{"label": "\u0623\u064a\u0627\u0645 \u062d\u062a\u0649 / \u0645\u0646 \u0627\u0644\u0627\u0646\u062a\u0647\u0627\u0621", "fieldname": "days_to_expiry", "fieldtype": "Int", "width": 145},
		{"label": "\u062d\u0627\u0644\u0629 \u0627\u0644\u0635\u0644\u0627\u062d\u064a\u0629", "fieldname": "expiry_status", "fieldtype": "Data", "width": 145},
		{"label": "\u0627\u0644\u0631\u0635\u064a\u062f \u0627\u0644\u062d\u0627\u0644\u064a", "fieldname": "qty", "fieldtype": "Float", "width": 120},
		{"label": "\u0648\u062d\u062f\u0629 \u0627\u0644\u0645\u062e\u0632\u0648\u0646", "fieldname": "stock_uom", "fieldtype": "Link", "options": "UOM", "width": 115},
		{"label": "\u0645\u062a\u0648\u0633\u0637 \u0639\u0645\u0631 \u0627\u0644\u0631\u0635\u064a\u062f (\u064a\u0648\u0645)", "fieldname": "average_age_days", "fieldtype": "Float", "width": 165},
		{"label": "\u0623\u0642\u062f\u0645 \u0631\u0635\u064a\u062f (\u064a\u0648\u0645)", "fieldname": "oldest_age_days", "fieldtype": "Int", "width": 140},
	]
	start = 0
	for index, limit in enumerate(age_ranges, start=1):
		label = f"\u0643\u0645\u064a\u0629 \u0639\u0645\u0631\u0647\u0627 {start} - {limit} \u064a\u0648\u0645"
		columns.append({"label": label, "fieldname": f"age_qty_{index}", "fieldtype": "Float", "width": 155})
		start = limit + 1
	columns.append({
		"label": f"\u0643\u0645\u064a\u0629 \u0639\u0645\u0631\u0647\u0627 {start}+ \u064a\u0648\u0645",
		"fieldname": f"age_qty_{len(age_ranges) + 1}",
		"fieldtype": "Float",
		"width": 155,
	})
	return columns


def build_rows(filters, item_details, batch_details, age_ranges, expiry_items):
	precision = cint(frappe.db.get_default("float_precision")) or 3
	allowed_groups = get_item_groups(filters.item_group) if filters.get("item_group") else None
	rows = []
	for item_dict in item_details.values():
		details = item_dict["details"]
		if allowed_groups and details.item_group not in allowed_groups:
			continue

		groups = build_stock_groups(item_dict, filters.as_on_date, age_ranges)
		for batch_no, stock in groups.items():
			if filters.get("batch_no") and batch_no != filters.batch_no:
				continue
			batch = batch_details.get(batch_no.casefold()) if batch_no else None
			status, expiry_days = get_expiry_status(
				batch,
				details.name in expiry_items,
				details.get("has_batch_no"),
				filters.as_on_date,
				filters.expiry_warning_days,
			)
			if filters.get("expiry_status") not in (None, "", ALL_STATUSES, status):
				continue

			qty = flt(stock["qty"], precision)
			if not qty:
				continue
			average_age = flt(stock["age_weighted"] / qty, 2) if qty > 0 else None
			row = {
				"item_code": details.name,
				"item_name": details.item_name,
				"warehouse": details.warehouse,
				"batch_no": batch_no or None,
				"expiry_date": batch.expiry_date if batch else None,
				"days_to_expiry": expiry_days,
				"expiry_status": status,
				"qty": qty,
				"stock_uom": details.stock_uom,
				"average_age_days": average_age,
				"oldest_age_days": stock["oldest_age"],
			}
			for index, bucket_qty in enumerate(stock["age_buckets"], start=1):
				row[f"age_qty_{index}"] = flt(bucket_qty, precision)
			rows.append(row)

	rows.sort(key=lambda row: (row["item_code"], row["warehouse"], row["batch_no"] or ""))
	return rows


def get_item_groups(item_group):
	return {item_group, *get_descendants_of("Item Group", item_group, ignore_permissions=True)}


def build_stock_groups(item_dict, as_on_date, age_ranges):
	groups = {}
	bucket_count = len(age_ranges) + 1
	for slot in item_dict.get("fifo_queue", []):
		if is_batch_slot(slot):
			batch_no = str(slot[BATCH_SLOT_BATCH_INDEX]) if slot[BATCH_SLOT_BATCH_INDEX] else None
			qty = flt(slot[BATCH_SLOT_QTY_INDEX])
			posting_date = slot[BATCH_SLOT_DATE_INDEX]
		else:
			batch_no = None
			qty = flt(slot[0]) if isinstance(slot[0], int | float) else 1.0
			posting_date = slot[1]

		if not posting_date or not qty:
			continue
		age_days = max(date_diff(as_on_date, getdate(posting_date)), 0)
		bucket = next((i for i, limit in enumerate(age_ranges) if age_days <= limit), len(age_ranges))
		stock = groups.setdefault(
			batch_no,
			{"qty": 0.0, "age_weighted": 0.0, "oldest_age": 0, "age_buckets": [0.0] * bucket_count},
		)
		stock["qty"] += qty
		stock["age_weighted"] += qty * age_days
		stock["oldest_age"] = max(stock["oldest_age"], age_days)
		stock["age_buckets"][bucket] += qty
	return groups


def get_expiry_status(batch, has_expiry_date, has_batch_no, as_on_date, warning_days):
	if not has_expiry_date and not (batch and batch.expiry_date):
		return NOT_APPLICABLE, None
	if not has_batch_no:
		return TRACKING_DISABLED, None
	if not batch:
		return NO_BATCH_DATA, None
	if not batch.expiry_date:
		return NO_EXPIRY, None

	days = date_diff(getdate(batch.expiry_date), as_on_date)
	if days < 0:
		return EXPIRED, days
	if days <= warning_days:
		return DUE_SOON, days
	return VALID, days


def get_ageing_chart(rows, age_ranges):
	if not rows:
		return {}
	fields = [f"age_qty_{i}" for i in range(1, len(age_ranges) + 2)]
	labels = []
	start = 0
	for limit in age_ranges:
		labels.append(f"{start}-{limit}")
		start = limit + 1
	labels.append(f"{start}+")
	return {
		"data": {
			"labels": labels,
			"datasets": [{"name": "\u0627\u0644\u0643\u0645\u064a\u0629", "values": [
				sum(flt(row.get(field)) for row in rows) for field in fields
			]}],
		},
		"type": "bar",
	}
