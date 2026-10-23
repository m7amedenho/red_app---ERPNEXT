"""Explicit, backed-up site migration. Run separately on each reviewed site."""
import ast
import json
import os
from datetime import datetime
import frappe


class AsyncMail(ast.NodeTransformer):
    def visit_Call(self, node):
        node = self.generic_visit(node)
        if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == "frappe" and node.func.attr == "sendmail":
            node.func.attr = "call"
            node.args.insert(0, ast.Constant("red_app.mobile_notifications.queue_email"))
            node.keywords = [k for k in node.keywords if k.arg != "now"]
            node.keywords.extend([
                ast.keyword(arg="doctype", value=ast.Attribute(value=ast.Name(id="doc", ctx=ast.Load()), attr="doctype", ctx=ast.Load())),
                ast.keyword(arg="docname", value=ast.Attribute(value=ast.Name(id="doc", ctx=ast.Load()), attr="name", ctx=ast.Load())),
            ])
        return node

    def visit_If(self, node):
        # Replace the hardcoded regional-owner routing, retaining the outer workflow logic.
        text = ast.unparse(node.test)
        if "doc.owner" in text and ("qebli_reps" in text or "bahri_reps" in text):
            return ast.parse('recipients = frappe.call("red_app.mobile_notifications.resolve_recipients", doctype=doc.doctype, docname=doc.name, target_role="WF - Region Manager")').body[0]
        return self.generic_visit(node)


def install():
    if frappe.local.site not in ("app.alexasfor.com", "nahda.alexasfor.com"):
        frappe.throw("Run this migration only on an explicitly reviewed site")
    scripts = frappe.get_all("Server Script", filters={"script": ["like", "%frappe.sendmail%"]}, fields=["name", "script", "disabled"])
    backup = {"site": frappe.local.site, "scripts": scripts,
        "permissions": frappe.get_all("Custom DocPerm", filters={"parent": "Expense Claim"}, fields=["*"]),
        "links": frappe.get_all("Sales Person", fields=["name", "employee", "custom_user"]),
        "employees": frappe.get_all("Employee", fields=["name", "user_id"]),
        "user_permissions": frappe.get_all("User Permission", filters={"allow": "Employee"}, fields=["*"]),
        "delivery_v2": frappe.conf.get("redline_delivery_v2")}
    directory = frappe.get_site_path("private", "backups")
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, "redline-delivery-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(backup, f, ensure_ascii=False, default=str)
    os.chmod(path, 0o600)
    from red_app.mobile_expenses import install as expenses_install
    from red_app.mobile_notifications import install as mail_install
    from red_app.fcm import install as push_install
    expenses_install()
    mail_install()
    push_install()
    changed = []
    for row in scripts:
        if row.name == "Stock Entry Issue Notification":
            # Replaced by the stock hook, which resolves Sales Person.custom_user.
            frappe.db.set_value("Server Script", row.name, "disabled", 1)
            changed.append(row.name)
            continue
        tree = AsyncMail().visit(ast.parse(row.script))
        script = ast.unparse(ast.fix_missing_locations(tree))
        compile(script, row.name, "exec")
        frappe.db.set_value("Server Script", row.name, "script", script)
        changed.append(row.name)
    from frappe.permissions import add_permission
    for role in ("WF - Region Manager", "Region Manager", "WF - General Manager"):
        if frappe.db.exists("Role", role):
            add_permission("Expense Claim", role, permlevel=0, ptype="read")
    links = []
    for rep in backup["links"]:
        if not rep.employee:
            continue
        employee_user = frappe.db.get_value("Employee", rep.employee, "user_id")
        if not rep.custom_user and employee_user and not frappe.db.exists("Sales Person", {"custom_user": employee_user}):
            frappe.db.set_value("Sales Person", rep.name, "custom_user", employee_user)
            links.append({"doctype": "Sales Person", "name": rep.name, "field": "custom_user"})
        elif rep.custom_user and not employee_user and frappe.db.exists("User", rep.custom_user) and not frappe.db.exists("Employee", {"user_id": rep.custom_user}):
            frappe.db.set_value("Employee", rep.employee, "user_id", rep.custom_user)
            links.append({"doctype": "Employee", "name": rep.employee, "field": "user_id"})
    sync_team_expense_permissions()
    frappe.clear_cache()
    return {"backup": path, "scripts": changed, "links": links}


def sync_team_expense_permissions():
    from red_app.mobile_team import team_scope
    users = set(frappe.get_all("Has Role", filters={"parenttype": "User", "role": ["in", ["WF - Region Manager", "Region Manager", "WF - General Manager"]]}, pluck="parent"))
    for user in users:
        if not frappe.db.exists("Employee", {"user_id": user, "status": "Active"}):
            continue
        _, reps = team_scope(user)
        for rep in reps:
            values = {"user": user, "allow": "Employee", "for_value": rep.employee,
                      "applicable_for": "Expense Claim", "apply_to_all_doctypes": 0}
            if not frappe.db.exists("User Permission", values):
                frappe.get_doc({"doctype": "User Permission", **values}).insert(ignore_permissions=True)
