"""Pure arithmetic for supplier discounts on a Purchase Invoice row."""

from decimal import Decimal, ROUND_HALF_UP
from typing import NamedTuple


FIXED_AMOUNT = "Fixed Amount"
PERCENTAGE = "Percentage"


class DiscountValues(NamedTuple):
	gross_amount: float
	discount_amount: float
	discount_percentage: float
	net_amount: float
	effective_unit_cost: float
	standard_unit_discount: float
	document_sign: int


def _decimal(value) -> Decimal:
	return Decimal(str(value or 0))


def _rounded(value: Decimal, precision: int) -> Decimal:
	quantum = Decimal(1).scaleb(-precision)
	return value.quantize(quantum, rounding=ROUND_HALF_UP)


def calculate_discount_values(
	qty,
	original_rate,
	discount_type=None,
	discount_value=0,
	*,
	currency_precision=2,
	rate_precision=6,
) -> DiscountValues:
	"""Normalize one total-row discount without depending on Frappe state.

	Amounts returned for a return row remain positive for display and standard
	per-unit rate calculation. ``document_sign`` carries the accounting sign for
	the audit register; ERPNext obtains the same sign from the row quantity.
	"""

	quantity = _decimal(qty)
	absolute_quantity = abs(quantity)
	rate = _decimal(original_rate)
	value = _decimal(discount_value)

	if rate < 0:
		raise ValueError("Original unit rate cannot be negative")
	if value < 0:
		raise ValueError("Discount value cannot be negative")
	if absolute_quantity == 0 and value:
		raise ValueError("A non-zero discount cannot be used with zero quantity")

	gross = _rounded(absolute_quantity * rate, currency_precision)
	if not discount_type or value == 0:
		discount = Decimal(0)
	elif discount_type == FIXED_AMOUNT:
		discount = _rounded(value, currency_precision)
		if discount > gross:
			raise ValueError("Fixed discount cannot exceed the row gross amount")
	elif discount_type == PERCENTAGE:
		if value > 100:
			raise ValueError("Discount percentage must be between 0 and 100")
		discount = _rounded(gross * value / Decimal(100), currency_precision)
	else:
		raise ValueError(f"Unsupported discount type: {discount_type}")

	net = _rounded(gross - discount, currency_precision)
	if absolute_quantity:
		effective_rate = _rounded(net / absolute_quantity, rate_precision)
		unit_discount = _rounded(rate - effective_rate, rate_precision)
	else:
		effective_rate = _rounded(rate, rate_precision)
		unit_discount = Decimal(0)

	percentage = _rounded(
		(discount / gross * Decimal(100)) if gross else Decimal(0), 2
	)
	return DiscountValues(
		gross_amount=float(gross),
		discount_amount=float(discount),
		discount_percentage=float(percentage),
		net_amount=float(net),
		effective_unit_cost=float(effective_rate),
		standard_unit_discount=float(unit_discount),
		document_sign=-1 if quantity < 0 else 1,
	)
