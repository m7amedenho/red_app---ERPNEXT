"""Reconcile legacy site scripts with the app's single workflow delivery path.

Run with bench --site SITE execute red_app.delivery_v3.install after deploying
the matching app code. The original scripts are backed up on the site first.
"""

import ast
import json
import os
import re
from datetime import datetime

import frappe

from red_app.delivery_setup import AsyncMail


DUPLICATE_PUSH_SCRIPTS = (
    "Notification Sales Order",
    "Notification Sales Invoice",
    "Notification Customers",
    "Notification Material Request",
    "Stock Entry Issue Notification",
)

AUTO_SUBMIT_SCRIPTS = (
    "تسليم طلبية المبيعات لغير المندوبين",
    "تسليم الفاتورة لغير المندوبين",
)


def install():
    if frappe.local.site not in ("app.alexasfor.com", "nahda.alexasfor.com"):
        frappe.throw("Site not reviewed for this migration")
    names = list(DUPLICATE_PUSH_SCRIPTS + AUTO_SUBMIT_SCRIPTS) + [
        "Filter Customers By Rep Territory", "إشعارات موافقات العملاء"]
    rows = frappe.get_all("Server Script", filters={"name": ["in", names]},
        fields=["name", "script", "disabled"])
    mail = frappe.get_all("Server Script", filters={"script": ["like", "%frappe.sendmail%"]},
        fields=["name", "script", "disabled"])
    all_rows = {row.name: row for row in rows + mail}
    backup_path = frappe.get_site_path("private", "backups",
        "redline-delivery-v3-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".json")
    os.makedirs(os.path.dirname(backup_path), exist_ok=True)
    with open(backup_path, "w", encoding="utf-8") as handle:
        json.dump({name: {"script": row.script, "disabled": row.disabled}
                   for name, row in all_rows.items()}, handle, ensure_ascii=False)
    os.chmod(backup_path, 0o600)

    from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
    create_custom_fields({"Customer": [{
        "fieldname": "custom_mobile_disabled_reason",
        "label": "سبب تعطيل العميل",
        "fieldtype": "Small Text",
        "insert_after": "disabled",
        "depends_on": "eval:doc.disabled",
        "no_copy": 1,
    }]})

    changed = []
    for name in AUTO_SUBMIT_SCRIPTS:
        row = all_rows.get(name)
        if row and "frappe.get_roles(current_user)" in row.script:
            source = row.script.replace("frappe.get_roles(current_user)",
                'frappe.db.get_all("Has Role", filters={"parent": current_user, '
                '"parenttype": "User"}, pluck="role")')
            compile(source, name, "exec")
            frappe.db.set_value("Server Script", name, "script", source)
            changed.append(name)

    for row in mail:
        source = row.script
        tree = AsyncMail().visit(ast.parse(source))
        updated = ast.unparse(ast.fix_missing_locations(tree))
        compile(updated, row.name, "exec")
        if updated != source:
            frappe.db.set_value("Server Script", row.name, "script", updated)
            changed.append(row.name)

    customer = all_rows.get("إشعارات موافقات العملاء")
    if customer:
        source = frappe.db.get_value("Server Script", customer.name, "script")
        marker = "if is_workflow_user and not is_admin:"
        if marker in source:
            source = source.replace(marker,
                'if is_workflow_user and not is_admin and '
                'frappe.db.get_value("Workflow", "موافقات العملاء", "is_active"):', 1)
            compile(source, customer.name, "exec")
            frappe.db.set_value("Server Script", customer.name, "script", source)
            changed.append(customer.name)

    customer_scope = all_rows.get("Filter Customers By Rep Territory")
    if customer_scope:
        source = customer_scope.script
        marker = "# Include explicit territory permissions for managers"
        if marker not in source:
            source, count = re.subn(
                r"(?m)^([ \t]*)managed_territories = list\(set\(managed_territories\)\)",
                lambda match: (
                    match.group(1) + marker + "\n" +
                    match.group(1) + 'managed_territories += frappe.get_all(\n' +
                    match.group(1) + '    "User Permission", filters={"user": frappe.session.user, "allow": "Territory"}, pluck="for_value"\n' +
                    match.group(1) + ')\n' +
                    match.group(0)
                ),
                source,
                count=1,
            )
            if count != 1:
                frappe.throw("Customer territory permission script shape changed")
            compile(source, customer_scope.name, "exec")
            frappe.db.set_value("Server Script", customer_scope.name, "script", source)
            changed.append(customer_scope.name)

    for name in DUPLICATE_PUSH_SCRIPTS:
        if name in all_rows and not all_rows[name].disabled:
            frappe.db.set_value("Server Script", name, "disabled", 1)
            changed.append(name)
    frappe.clear_cache()
    return {"backup": backup_path, "changed": sorted(set(changed))}


def after_migrate():
    if frappe.local.site in ("app.alexasfor.com", "nahda.alexasfor.com") and frappe.conf.get("redline_delivery_v2"):
        return install()
