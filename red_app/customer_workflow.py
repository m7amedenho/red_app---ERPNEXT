"""Start customer approval at the creator's actual authority level."""

import json
import os
from datetime import datetime

import frappe

from red_app.workflow_routing import (
    DRAFT,
    REGION_PENDING,
    creator_level,
    is_new_document,
    uses_custom_workflow,
)


WORKFLOW = "موافقات العملاء"
REGION = REGION_PENDING
ACCOUNTS = "في انتظار الحسابات"
APPROVED = "معتمد نهائيا"


def initial_state(user):
    level = creator_level(user)
    if level == "region_manager":
        return REGION
    if level == "sales_rep":
        return DRAFT
    return None


def after_insert(doc, method=None):
    if not frappe.db.get_value("Workflow", WORKFLOW, "is_active"):
        return
    state = initial_state(doc.owner)
    if state is None:
        # Non-field users bypass the custom workflow before insert; leave
        # their regular enabled customer untouched here.
        return
    disabled = 0 if state == APPROVED else 1
    frappe.db.set_value("Customer", doc.name, {
        "workflow_state": state, "disabled": disabled,
    }, update_modified=False)
    doc.workflow_state = state
    doc.disabled = disabled


def sync_disabled(doc, method=None):
    if not frappe.db.get_value("Workflow", WORKFLOW, "is_active"):
        return
    if not uses_custom_workflow(doc):
        return
    if is_new_document(doc):
        doc.workflow_state = initial_state(doc.owner)
        return
    state = doc.get("workflow_state")
    if not state:
        return
    desired = 0 if state == APPROVED else 1
    if int(doc.disabled or 0) != desired:
        doc.disabled = desired


def install():
    """Activate the customer workflow without blocking legacy usable customers."""
    if frappe.local.site not in ("app.alexasfor.com", "nahda.alexasfor.com"):
        frappe.throw("Site not reviewed for customer workflow migration")
    workflow = frappe.get_doc("Workflow", WORKFLOW)
    script = frappe.get_doc("Server Script", "Filter Customers By Rep Territory")
    legacy = frappe.get_all("Customer", filters={"workflow_state": "مسودة"},
                            fields=["name", "disabled", "owner"])
    backup = frappe.get_site_path("private", "backups",
        "redline-customer-workflow-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".json")
    os.makedirs(os.path.dirname(backup), exist_ok=True)
    with open(backup, "w", encoding="utf-8") as handle:
        json.dump({"workflow": workflow.as_dict(), "permission_script": script.script,
                   "legacy": legacy}, handle, ensure_ascii=False, default=str)
    os.chmod(backup, 0o600)

    source = script.script
    source = source.replace("if is_rep:\n", "if is_rep and not is_region_manager:\n", 1)
    # A creator must always see their own customer, even if an admin later
    # changes its territory or the manager's territory map is incomplete.
    marker = "# Creator can always see their own customer"
    if marker not in source:
        source += ("\n" + marker + "\nif conditions:\n"
                   "    conditions = f\"({conditions} or `tabCustomer`.`owner` = "
                   "{frappe.db.escape(frappe.session.user)})\"\n")
    compile(source, script.name, "exec")
    if source != script.script:
        script.script = source
        script.save(ignore_permissions=True)

    for state in workflow.states:
        if state.state == "مطلوب تعديل":
            state.allow_edit = "All"
    new_transitions = (
        ("WF - Region Manager", REGION, "إعادة إرسال للاعتماد"),
        ("WF - Accounts Manager", ACCOUNTS, "إعادة إرسال للحسابات"),
    )
    for role, target, action in new_transitions:
        if not any(t.state == "مطلوب تعديل" and t.allowed == role and
                   t.next_state == target for t in workflow.transitions):
            workflow.append("transitions", {
                "state": "مطلوب تعديل", "action": action,
                "next_state": target, "allowed": role,
                "condition": "doc.owner == frappe.session.user",
                "allow_self_approval": 1,
            })
    workflow.is_active = 1
    workflow.save(ignore_permissions=True)
    # Existing enabled customers were already usable in production. Preserve
    # that behavior by recording the effective approval they had before the
    # workflow was activated. Leave disabled and already-pending rows intact.
    for row in legacy:
        if frappe.local.site == "nahda.alexasfor.com" and \
                row.name == "CUST-2026-00397" and \
                row.owner == "emad.khames@redtch.com":
            frappe.db.set_value("Customer", row.name,
                {"workflow_state": REGION, "disabled": 1}, update_modified=False)
        elif not row.disabled:
            frappe.db.set_value("Customer", row.name, "workflow_state", APPROVED,
                                update_modified=False)
    frappe.clear_cache()
    return {"backup": backup, "grandfathered": sum(not r.disabled for r in legacy)}


def after_migrate():
    from red_app.delivery_v3 import after_migrate as delivery_after_migrate
    from red_app.translation_fixes import after_migrate as translations_after_migrate
    from red_app.office_customer_access import share_existing_customers_with_offices

    delivery_after_migrate()
    translations_after_migrate()
    share_existing_customers_with_offices()
    if frappe.local.site in ("app.alexasfor.com", "nahda.alexasfor.com") and \
            not frappe.db.get_value("Workflow", WORKFLOW, "is_active"):
        return install()
