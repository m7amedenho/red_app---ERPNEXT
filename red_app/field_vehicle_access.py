import frappe

FIELD_ROLES = {"Field Sales Rep", "WF - Sales Rep", "Region Manager", "WF - Region Manager"}


def _scope(user):
    user = user or frappe.session.user
    if user == "Administrator" or not FIELD_ROLES.intersection(frappe.get_roles(user)):
        return None
    ids = frappe.get_all("Employee", filters={"user_id": user, "status": "Active"},
                         pluck="name", limit_page_length=2)
    return ids[0] if len(ids) == 1 else ""


def _plates(employee):
    if not employee:
        return []
    return frappe.get_all("Vehicle", filters={"employee": employee}, pluck="name")


def vehicle_permission(doc, user=None, ptype=None, **kwargs):
    employee = _scope(user)
    if employee is None:
        return True
    if not employee or not doc or not doc.name:
        return False
    plate = doc.name if doc.doctype == "Vehicle" else doc.get("license_plate")
    return bool(plate and plate in _plates(employee) and doc.get("employee") == employee)


def log_query(user=None, **kwargs):
    employee = _scope(user)
    if employee is None:
        return ""
    plates = _plates(employee)
    if not plates:
        return "1=0"
    values = ", ".join(frappe.db.escape(x) for x in plates)
    return f"`tabVehicle Log`.`employee` = {frappe.db.escape(employee)} AND `tabVehicle Log`.`license_plate` IN ({values})"
