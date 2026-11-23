"""Exchange-rate compatibility for local display currency aliases.

ERPNext's external providers require ISO codes. Existing companies use the
Arabic Currency master ``جنيه`` and must not be renamed because historical
documents and accounts already reference it.
"""

import frappe
from frappe.utils import getdate
from erpnext.setup.utils import get_exchange_rate as core_get_exchange_rate
from erpnext.setup.utils import get_stored_exchange_rate


CURRENCY_ALIASES = {"جنيه": "EGP"}


def iso_currency(currency):
	return CURRENCY_ALIASES.get(currency, currency)


@frappe.whitelist()
def get_exchange_rate(from_currency, to_currency, transaction_date=None, args=None):
	if not (from_currency and to_currency):
		return None
	if from_currency == to_currency:
		return 1
	transaction_date = getdate(transaction_date or frappe.utils.today())

	stored = get_stored_exchange_rate(from_currency, to_currency, transaction_date, args)
	if stored is not None:
		return stored
	reverse = get_stored_exchange_rate(to_currency, from_currency, transaction_date, args)
	if reverse:
		return 1 / reverse

	mapped_from = iso_currency(from_currency)
	mapped_to = iso_currency(to_currency)
	rate = core_get_exchange_rate(mapped_from, mapped_to, transaction_date, args)
	if rate:
		_save_alias_rate(from_currency, to_currency, transaction_date, rate, args)
	return rate


def _save_alias_rate(from_currency, to_currency, transaction_date, rate, args=None):
	if from_currency == iso_currency(from_currency) and to_currency == iso_currency(to_currency):
		return
	filters = {
		"date": transaction_date,
		"from_currency": from_currency,
		"to_currency": to_currency,
	}
	if frappe.db.exists("Currency Exchange", filters):
		return
	doc = frappe.get_doc({
		"doctype": "Currency Exchange",
		**filters,
		"exchange_rate": rate,
		# ERPNext 16 requires every Currency Exchange record to be applicable
		# to buying, selling, or both. A generic lookup is valid for both.
		"for_buying": 1 if args in (None, "for_buying") else 0,
		"for_selling": 1 if args in (None, "for_selling") else 0,
	})
	doc.insert(ignore_permissions=True)


def install():
	if frappe.db.exists("Currency", "EGP"):
		return
	frappe.get_doc({
		"doctype": "Currency",
		"currency_name": "EGP",
		"enabled": 1,
		"fraction": "Piaster",
		"fraction_units": 100,
	}).insert(ignore_permissions=True)
