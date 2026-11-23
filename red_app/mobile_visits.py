"""Permission-safe mobile query for customer visits."""

import frappe
from frappe.utils import getdate

from red_app.mobile_team import team_scope


MANAGER_ROLES = {"WF - Region Manager", "Region Manager", "WF - General Manager", "System Manager"}


def _allowed_sales_people(user):
	roles = set(frappe.get_roles(user))
	own = set(frappe.get_all("Sales Person", filters={"custom_user": user, "enabled": 1}, pluck="name"))
	if roles.intersection(MANAGER_ROLES):
		_, team = team_scope(user)
		own.update(row.name for row in team)
	return sorted(own)


@frappe.whitelist()
def list_visits(sales_person=None, visit_type=None, customer=None, from_date=None, to_date=None, limit=200):
	user = frappe.session.user
	if user == "Guest":
		frappe.throw("Login required", frappe.PermissionError)
	allowed = _allowed_sales_people(user)
	if not allowed:
		return []
	if sales_person and sales_person not in allowed:
		frappe.throw("لا يمكنك عرض زيارات مندوب خارج نطاقك", frappe.PermissionError)

	filters = {"sales_person": sales_person or ["in", allowed], "docstatus": ["<", 2]}
	if visit_type:
		filters["visit_type"] = visit_type
	if customer:
		filters["customer"] = customer
	if from_date and to_date:
		filters["visit_datetime"] = ["between", [getdate(from_date), getdate(to_date)]]
	elif from_date:
		filters["visit_datetime"] = [">=", getdate(from_date)]
	elif to_date:
		filters["visit_datetime"] = ["<=", getdate(to_date)]

	return frappe.get_all(
		"Customer Visit",
		filters=filters,
		fields=["name", "customer", "sales_person", "territory", "visit_type", "visit_datetime", "notes", "reference_doctype", "reference_name"],
		order_by="visit_datetime desc",
		limit_page_length=min(max(int(limit), 1), 500),
	)
