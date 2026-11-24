"""Workflow notifications independent from saving business documents."""
import hashlib
from html import escape
import frappe


@frappe.whitelist()
def resolve_recipients(doctype, docname, target_role=None):
    if not frappe.flags.in_safe_exec:
        frappe.throw("هذه الدالة مخصصة لأتمتة النظام", frappe.PermissionError)
    doc = frappe.get_doc(doctype, docname)
    if target_role == "WF - Region Manager":
        return manager_users(doc.owner)
    return []


@frappe.whitelist()
def queue_email(recipients, subject, message, doctype, docname, **kwargs):
    if not frappe.flags.in_safe_exec:
        frappe.throw("هذه الدالة مخصصة لأتمتة النظام", frappe.PermissionError)
    # Older Server Scripts used to build large workflow emails (and sometimes
    # approval/rejection links).  Delivery v2 creates the canonical Frappe
    # Notification Log and the matching simple email from the document hook.
    # Silencing the legacy path avoids duplicate and conflicting messages.
    if frappe.conf.get("redline_delivery_v2"):
        return
    doc = frappe.get_doc(doctype, docname)
    recipients = [recipients] if isinstance(recipients, str) else recipients
    for recipient in set(recipients or []):
        event = hashlib.sha256(f"{doctype}:{docname}:{doc.modified}:{subject}:{recipient}".encode()).hexdigest()
        frappe.enqueue("red_app.mobile_notifications.deliver_email", queue="short",
            enqueue_after_commit=True, job_id="mail-" + event, deduplicate=True,
            recipient=recipient, subject=subject, message=message,
            doctype=doctype, docname=docname, event_id=event)


def deliver_email(recipient, subject, message, doctype, docname, event_id):
    user = frappe.db.get_value("User", {"email": recipient, "enabled": 1}, "name")
    if not user and frappe.db.exists("User", recipient):
        return  # Never send mail for a disabled ERP user.
    # This job runs only after the source transaction committed. Native Email Queue
    # retains rejected recipients without failing the business document save.
    try:
        frappe.sendmail(recipients=[recipient], subject=subject, message=message,
            reference_doctype=doctype, reference_name=docname, now=False)
    except Exception as exc:
        frappe.log_error(title="Workflow email failed", message=f"{event_id}: {type(exc).__name__}")


def manager_users(owner):
    rep = frappe.db.get_value("Sales Person", {"custom_user": owner}, ["name", "parent_sales_person"], as_dict=True)
    if not rep:
        return []
    managers = {rep.parent_sales_person}
    for territory in frappe.get_all("Territory", filters={"custom_sales_person": rep.name}, fields=["lft", "rgt"]):
        managers.update(frappe.get_all("Territory", filters={"lft": ["<=", territory.lft], "rgt": [">=", territory.rgt]}, pluck="territory_manager"))
    users = []
    for name in managers:
        if not name:
            continue
        sp = frappe.db.get_value("Sales Person", name, ["custom_user", "employee"], as_dict=True)
        if sp:
            user = sp.custom_user or frappe.db.get_value("Employee", sp.employee, "user_id")
            if user:
                users.append(user)
    return list(set(users))


def _user_in_company(user, company):
    if not company:
        return True
    employee_company = frappe.db.get_value("Employee", {"user_id": user}, "company")
    if employee_company:
        return employee_company == company
    allowed = frappe.get_all("User Permission", filters={"user": user, "allow": "Company"},
        pluck="for_value")
    return not allowed or company in allowed


DOCTYPE_LABELS = {
    "Sales Order": "طلبية المبيعات",
    "Sales Invoice": "فاتورة المبيعات",
    "Customer": "العميل",
    "Material Request": "طلب المواد",
}

ROLE_LABELS = (
    ("WF - General Manager", "مدير الشركة"),
    ("WF - Accounts Manager", "مدير الحسابات"),
    ("WF - Region Manager", "مدير المنطقة"),
    ("Region Manager", "مدير المنطقة"),
    ("WF - Sales Rep", "مندوب المبيعات"),
)


def workflow_actor(user=None):
    user = user or frappe.session.user
    full_name = frappe.db.get_value("User", user, "full_name") or user
    roles = set(frappe.get_roles(user))
    role_label = next((label for role, label in ROLE_LABELS if role in roles), "مستخدم النظام")
    return full_name, role_label


def workflow_subject(doc, state, actor_name, actor_role):
    label = DOCTYPE_LABELS.get(doc.doctype, doc.doctype)
    if state == "مرفوض":
        return f"تم رفض {label} {doc.name} من قبل {actor_name} ({actor_role})"
    if state in ("معتمد نهائيا", "معتمد (مكتب)"):
        return f"تم اعتماد {label} {doc.name} بواسطة {actor_name} ({actor_role})"
    if state == "مطلوب تعديل":
        return f"طُلب تعديل {label} {doc.name} بواسطة {actor_name} ({actor_role})"
    return f"{label} {doc.name}: {state} — بواسطة {actor_name} ({actor_role})"


def on_document_updated(doc, method=None):
    if not frappe.conf.get("redline_delivery_v2"):
        return
    old = doc.get_doc_before_save()
    state = doc.get("workflow_state")
    if not state or (old and old.get("workflow_state") == state):
        return
    recipients = []
    if state == "في انتظار مدير المنطقة":
        if doc.doctype == "Customer" and "WF - Region Manager" in frappe.get_roles(doc.owner):
            recipients = [doc.owner]
        else:
            recipients = manager_users(doc.owner)
    elif state in ("في انتظار الحسابات", "في انتظار المدير العام"):
        role = "WF - Accounts Manager" if state == "في انتظار الحسابات" else "WF - General Manager"
        recipients = frappe.get_all("Has Role", filters={"parenttype": "User", "role": role}, pluck="parent")
        if doc.get("company"):
            recipients = [u for u in recipients if _user_in_company(u, doc.company)]
        # Approval by the preceding stage matters to the representative too.
        if doc.owner not in recipients:
            recipients.append(doc.owner)
    elif state in ("مطلوب تعديل", "مرفوض", "معتمد نهائيا", "معتمد (مكتب)",
                   "في انتظار أمين المخزن", "تم النقل"):
        recipients = [doc.owner]
        if state == "مرفوض":
            recipients.extend(manager_users(doc.owner))
            if old and old.get("workflow_state") == "في انتظار المدير العام":
                accounts = frappe.get_all("Has Role", filters={"parenttype": "User",
                    "role": "WF - Accounts Manager"}, pluck="parent")
                if doc.get("company"):
                    accounts = [user for user in accounts if _user_in_company(user, doc.company)]
                recipients.extend(accounts)
    actor_name, actor_role = workflow_actor(doc.modified_by)
    schedule(doc, recipients, workflow_subject(doc, state, actor_name, actor_role))


def on_stock_submitted(doc, method=None):
    if not frappe.conf.get("redline_delivery_v2") or doc.purpose != "Material Transfer" or not doc.get("custom_sales_rep"):
        return
    user = frappe.db.get_value("Sales Person", doc.custom_sales_rep, "custom_user")
    if user:
        schedule(doc, [user] + manager_users(user), f"بضاعة في الطريق: {doc.name}")


def schedule(doc, recipients, subject):
    users = sorted({u for u in recipients if u and frappe.db.get_value("User", u, "enabled")})
    if not users:
        return
    event_id = hashlib.sha256(f"{doc.doctype}:{doc.name}:{doc.modified}:{subject}".encode()).hexdigest()
    frappe.enqueue("red_app.mobile_notifications.deliver", queue="short", enqueue_after_commit=True,
        job_id="workflow-" + event_id, deduplicate=True, users=users,
        subject=subject, doctype=doc.doctype, docname=doc.name, event_id=event_id)


def deliver(users, subject, doctype, docname, event_id):
    url = frappe.utils.get_url_to_form(doctype, docname)
    body = f'<div dir="rtl"><p>{escape(subject)}</p><a href="{escape(url, quote=True)}">فتح المستند في النظام</a></div>'
    for user in users:
        if not frappe.db.get_value("User", user, "enabled"):
            continue
        key = hashlib.sha256(f"{event_id}:{user}".encode()).hexdigest()
        if frappe.db.exists("Notification Log", {"custom_delivery_key": key}):
            continue
        frappe.get_doc({"doctype": "Notification Log", "subject": subject,
            "email_content": body, "type": "Alert", "for_user": user,
            "document_type": doctype, "document_name": docname,
            "custom_delivery_key": key}).insert(ignore_permissions=True)
        email = frappe.db.get_value("User", user, "email")
        if email:
            frappe.sendmail(recipients=[email], subject=subject, message=body,
                reference_doctype=doctype, reference_name=docname, now=False)


def on_workflow_action_created(action, method=None):
    """Notify every user who can act, independently of Workflow email flags.

    Workflow Action is Frappe's canonical representation of "the turn is now
    yours".  Hooking it keeps this valid for every active Workflow without
    hard-coding DocTypes or state names.
    """
    if action.status != "Open" or not action.reference_doctype or not action.reference_name:
        return

    from frappe.model.workflow import get_workflow_name
    from frappe.workflow.doctype.workflow_action.workflow_action import (
        get_doc_workflow_state,
        get_next_possible_transitions,
        get_users_next_action_data,
    )

    doc = frappe.get_doc(action.reference_doctype, action.reference_name)
    workflow = get_workflow_name(doc.doctype)
    if not workflow:
        return
    transitions = get_next_possible_transitions(workflow, get_doc_workflow_state(doc), doc)
    users = list(get_users_next_action_data(transitions, doc))
    label = DOCTYPE_LABELS.get(doc.doctype, doc.doctype)
    subject = f"مطلوب إجراء على {label} {doc.name}"
    schedule(doc, users, subject)


def on_workflow_action_updated(action, method=None):
    """Tell the document owner when a workflow action is completed."""
    old = action.get_doc_before_save()
    if action.status != "Completed" or (old and old.status == "Completed"):
        return
    if not action.reference_doctype or not action.reference_name:
        return

    doc = frappe.get_doc(action.reference_doctype, action.reference_name)
    state = doc.get("workflow_state") or action.workflow_state
    actor = action.completed_by or doc.modified_by
    actor_name, actor_role = workflow_actor(actor)
    schedule(doc, [doc.owner], workflow_subject(doc, state, actor_name, actor_role))


def install():
    from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
    create_custom_fields({"Notification Log": [{"fieldname": "custom_delivery_key", "label": "Delivery Key",
        "fieldtype": "Data", "unique": 1, "read_only": 1, "no_copy": 1}]})
