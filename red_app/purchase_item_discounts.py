"""Purchase Invoice item discounts integrated through ERPNext core fields."""

import frappe

from red_app.purchase_item_discount_calculator import (
	FIXED_AMOUNT,
	PERCENTAGE,
	calculate_discount_values,
)


ENABLE_FIELD = "custom_enable_item_purchase_discount"


def get_custom_fields():
	return {
		"Company": [
			{
				"fieldname": ENABLE_FIELD,
				"label": "Enable Item Purchase Discounts",
				"fieldtype": "Check",
				"default": "0",
				"insert_after": "default_discount_account",
				"description": "Enable fixed-total or percentage supplier discounts per Purchase Invoice item.",
			}
		],
		"Purchase Invoice Item": [
			{
				"fieldname": "custom_item_discount_type",
				"label": "Item Discount Type",
				"fieldtype": "Select",
				"options": "\nFixed Amount\nPercentage",
				"insert_after": "discount_amount",
			},
			{
				"fieldname": "custom_item_discount_value",
				"label": "Item Discount Value",
				"fieldtype": "Currency",
				"options": "currency",
				"insert_after": "custom_item_discount_type",
			},
			{
				"fieldname": "custom_original_unit_rate",
				"label": "Original Unit Rate",
				"fieldtype": "Currency",
				"options": "currency",
				"read_only": 1,
				"insert_after": "custom_item_discount_value",
			},
			{
				"fieldname": "custom_item_gross_amount",
				"label": "Item Gross Amount",
				"fieldtype": "Currency",
				"options": "currency",
				"read_only": 1,
				"insert_after": "custom_original_unit_rate",
			},
			{
				"fieldname": "custom_item_discount_amount",
				"label": "Item Discount Amount",
				"fieldtype": "Currency",
				"options": "currency",
				"read_only": 1,
				"insert_after": "custom_item_gross_amount",
			},
			{
				"fieldname": "custom_item_discount_percentage",
				"label": "Item Discount Percentage",
				"fieldtype": "Percent",
				"read_only": 1,
				"insert_after": "custom_item_discount_amount",
			},
			{
				"fieldname": "custom_item_net_amount",
				"label": "Item Net Amount",
				"fieldtype": "Currency",
				"options": "currency",
				"read_only": 1,
				"insert_after": "custom_item_discount_percentage",
			},
			{
				"fieldname": "custom_effective_unit_cost",
				"label": "Effective Unit Cost",
				"fieldtype": "Currency",
				"options": "currency",
				"read_only": 1,
				"insert_after": "custom_item_net_amount",
			},
		],
	}


def install():
	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

	create_custom_fields(get_custom_fields(), update=True)


def is_enabled(company):
	return bool(company and frappe.get_cached_value("Company", company, ENABLE_FIELD))


def apply_purchase_item_discounts(doc, method=None):
	"""Adapt custom total-row discounts before ERPNext calculates totals.

	Rows which have never used this feature are deliberately untouched so native
	Pricing Rule and per-unit discount behavior remains exactly as ERPNext set it.
	"""

	if not is_enabled(doc.company):
		return

	for item in doc.items:
		discount_type = item.get("custom_item_discount_type")
		discount_value = item.get("custom_item_discount_value") or 0
		original_rate = item.get("custom_original_unit_rate") or 0
		uses_custom_discount = bool(discount_type or discount_value or original_rate)
		if not uses_custom_discount:
			continue

		if not original_rate:
			original_rate = item.rate or 0

		try:
			values = calculate_discount_values(
				item.qty,
				original_rate,
				discount_type,
				discount_value,
				currency_precision=item.precision("custom_item_gross_amount"),
				rate_precision=item.precision("rate"),
			)
		except ValueError as exc:
			frappe.throw(str(exc))

		item.custom_original_unit_rate = original_rate
		item.custom_item_gross_amount = values.gross_amount
		item.custom_item_discount_amount = values.discount_amount
		item.custom_item_discount_percentage = values.discount_percentage
		item.custom_item_net_amount = values.net_amount
		item.custom_effective_unit_cost = values.effective_unit_cost

		# Feed the normalized result into ERPNext's standard calculation path.
		# Its tax, valuation, SLE and GL code continues to own all posting.
		item.price_list_rate = original_rate
		item.discount_amount = values.standard_unit_discount
		item.discount_percentage = (
			values.discount_percentage if discount_type == PERCENTAGE and discount_value else 0
		)
		item.rate = values.effective_unit_cost


def build_register_values(doc, item):
	sign = -1 if getattr(doc, "is_return", 0) or (item.qty or 0) < 0 else 1
	amended_from_register = None
	if getattr(doc, "amended_from", None):
		amended_from_register = frappe.db.get_value(
			"Purchase Discount Register",
			{
				"purchase_invoice": doc.amended_from,
				"item_code": item.item_code,
				"source_row_idx": item.idx,
			},
			"name",
		)
	return {
		"doctype": "Purchase Discount Register",
		"company": doc.company,
		"supplier": doc.supplier,
		"purchase_invoice": doc.name,
		"purchase_invoice_item": item.name,
		"source_row_idx": item.idx,
		"item_code": item.item_code,
		"item_name": item.item_name,
		"warehouse": item.warehouse,
		"posting_date": doc.posting_date,
		"currency": doc.currency,
		"quantity": item.qty,
		"original_unit_rate": item.custom_original_unit_rate,
		"original_amount": sign * abs(item.custom_item_gross_amount or 0),
		"discount_type": item.custom_item_discount_type,
		"discount_value": item.custom_item_discount_value,
		"discount_percentage": item.custom_item_discount_percentage,
		"discount_amount": sign * abs(item.custom_item_discount_amount or 0),
		"net_amount": sign * abs(item.custom_item_net_amount or 0),
		"effective_unit_cost": item.custom_effective_unit_cost,
		"status": "Submitted",
		"is_return": 1 if sign < 0 else 0,
		"amended_from_register": amended_from_register,
	}


def sync_discount_registers(doc, method=None):
	if not is_enabled(doc.company):
		return
	for item in doc.items:
		if not (item.get("custom_item_discount_amount") or 0):
			continue
		if frappe.db.exists(
			"Purchase Discount Register", {"purchase_invoice_item": item.name}
		):
			continue
		frappe.get_doc(build_register_values(doc, item)).insert(ignore_permissions=True)


def cancel_discount_registers(doc, method=None):
	frappe.db.set_value(
		"Purchase Discount Register",
		{"purchase_invoice": doc.name},
		"status",
		"Cancelled",
		update_modified=False,
	)
