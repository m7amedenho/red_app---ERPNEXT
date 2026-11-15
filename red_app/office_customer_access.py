"""Let office accounts read shared customer records across companies.

Customer Credit Limit rows can point to a company outside an office user's
company permission. Frappe then blocks the whole Customer document. Read-only
shares let offices see the customer and all its details without widening their
company access on invoices, orders, or other company-bound documents.
"""

import frappe


CUSTOMER_ACCESS_SITES = {"nahda.alexasfor.com", "app.alexasfor.com"}
RESTRICTED_OFFICE_USERS = {"audit.office@redtch.com", "p.office@redtch.com"}


def _office_users():
	return [
		user.name
		for user in frappe.get_all("User", filters={"enabled": 1}, fields=["name"])
		if "office" in user.name.lower() and user.name not in RESTRICTED_OFFICE_USERS
	]


def _ensure_customer_read_shares(customer_names=None):
	if frappe.local.site not in CUSTOMER_ACCESS_SITES:
		return {"customers": 0, "shares_created": 0}

	office_users = _office_users()
	if not office_users:
		return {"customers": 0, "shares_created": 0}

	customers = frappe.get_all(
		"Customer",
		filters={"name": ["in", customer_names]} if customer_names else None,
		fields=["name"],
	)
	if not customers:
		return {"customers": 0, "shares_created": 0}

	shares = frappe.get_all(
		"DocShare",
		filters={
			"share_doctype": "Customer",
			"share_name": ["in", [customer.name for customer in customers]],
			"user": ["in", office_users],
		},
		fields=["name", "share_name", "user", "read"],
	)
	existing = {(share.share_name, share.user): share for share in shares}
	created = 0

	for customer in customers:
		for user in office_users:
			share = existing.get((customer.name, user))
			if share:
				if not share.read:
					frappe.db.set_value("DocShare", share.name, "read", 1, update_modified=False)
				continue

			frappe.share.add_docshare(
				"Customer",
				customer.name,
				user=user,
				read=1,
				write=0,
				submit=0,
				share=0,
				notify=0,
				flags={"ignore_share_permission": True},
			)
			created += 1

	return {"customers": len(customers), "shares_created": created}


def share_customer_with_offices(doc, method=None):
	"""Share each new customer read-only with office accounts."""
	return _ensure_customer_read_shares([doc.name])


def share_existing_customers_with_offices(doc=None, method=None):
	"""Backfill read-only office access to existing customers after migration."""
	if doc and ("office" not in doc.name.lower() or not doc.enabled):
		return {"customers": 0, "shares_created": 0}
	return _ensure_customer_read_shares()
