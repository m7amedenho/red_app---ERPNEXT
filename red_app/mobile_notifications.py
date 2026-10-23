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
    if user:
        if frappe.db.exists("Notification Log", {"custom_delivery_key": event_id}):
            return
        frappe.get_doc({"doctype": "Notification Log", "subject": subject,
            "email_content": message, "type": "Alert", "for_user": user,
            "document_type": doctype, "document_name": docname,
            "custom_delivery_key": event_id}).insert(ignore_permissions=True)
    # This job runs only after the source transaction committed. Native Email Queue
    # retains rejected recipients without failing the business document save.
    try:
        frappe.sendmail(recipients=[recipient], subject=subject, message=message,
            reference_doctype=doctype, reference_name=docname, now=True)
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


def on_document_updated(doc, method=None):
    if not frappe.conf.get("redline_delivery_v2"):
        return
    old = doc.get_doc_before_save()
    state = doc.get("workflow_state")
    if not state or (old and old.get("workflow_state") == state):
        return
    recipients = []
    if state == "في انتظار مدير المنطقة":
        recipients = manager_users(doc.owner)
    elif state in ("في انتظار الحسابات", "في انتظار المدير العام"):
        role = "WF - Accounts Manager" if state == "في انتظار الحسابات" else "WF - General Manager"
        recipients = frappe.get_all("Has Role", filters={"parenttype": "User", "role": role}, pluck="parent")
        if doc.get("company"):
            recipients = [u for u in recipients if frappe.db.get_value("Employee", {"user_id": u}, "company") == doc.company]
    elif state in ("مطلوب تعديل", "مرفوض", "معتمد نهائيا"):
        recipients = [doc.owner]
    schedule(doc, recipients, f"{doc.doctype} {doc.name}: {state}")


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
        email = frappe.db.get_value("User", user, "email")
        key = hashlib.sha256(f"{event_id}:{user}".encode()).hexdigest()
        if frappe.db.exists("Notification Log", {"custom_delivery_key": key}):
            continue
        log = frappe.get_doc({"doctype": "Notification Log", "subject": subject,
            "email_content": body, "type": "Alert", "for_user": user,
            "document_type": doctype, "document_name": docname,
            "custom_delivery_key": key}).insert(ignore_permissions=True)
        if email:
            # Runs after business commit in a worker. SMTP failures remain in Email Queue.
            try:
                frappe.sendmail(recipients=[email], subject=subject, message=body,
                    reference_doctype=doctype, reference_name=docname, now=True)
            except Exception as exc:
                frappe.log_error(title="Workflow email failed", message=f"{log.name}: {type(exc).__name__}")


def install():
    from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
    create_custom_fields({"Notification Log": [{"fieldname": "custom_delivery_key", "label": "Delivery Key",
        "fieldtype": "Data", "unique": 1, "read_only": 1, "no_copy": 1}]})
