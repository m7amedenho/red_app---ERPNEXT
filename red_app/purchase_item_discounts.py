"""Purchase Invoice item discounts integrated through ERPNext core fields."""

import frappe

from red_app.purchase_item_discount_calculator import (
	FIXED_AMOUNT,
	PERCENTAGE,
	calculate_discount_values,
)


ENABLE_FIELD = "custom_enable_item_purchase_discount"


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
