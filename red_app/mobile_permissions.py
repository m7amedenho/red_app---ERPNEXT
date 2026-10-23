import frappe


def _employees(user):
    roles = set(frappe.get_roles(user))
    if user == "Administrator" or "System Manager" in roles:
        return None
    managers = {"WF - Region Manager", "Region Manager", "WF - General Manager"}
    if not roles.intersection(managers | {"WF - Sales Rep", "Field Sales Rep"}):
        return None
    own = frappe.db.get_value("Employee", {"user_id": user, "status": "Active"}, "name")
    names = {own} if own else set()
    if roles.intersection(managers):
        from red_app.mobile_team import team_scope
        _, reps = team_scope(user)
        names.update(r.employee for r in reps if r.employee)
    return names


def expense_query(user=None):
    if not frappe.conf.get("redline_delivery_v2"):
        return ""
    employees = _employees(user or frappe.session.user)
    if employees is None:
        return ""
    if not employees:
        return "1=0"
    return "`tabExpense Claim`.employee in (" + ",".join(frappe.db.escape(e) for e in employees) + ")"


def expense_permission(doc, user=None, ptype=None):
    if not frappe.conf.get("redline_delivery_v2"):
        return True
    employees = _employees(user or frappe.session.user)
    if employees is not None and doc.employee not in employees:
        return False
    return True
