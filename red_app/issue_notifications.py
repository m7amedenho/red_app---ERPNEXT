"""Notifications related to internal memos stored as ERPNext Issue."""

import frappe


def setup_issue_permissions():
    """Install the least-privilege Issue permissions needed by the mobile app."""
    roles = {
        "Field Sales Rep": {"if_owner": 1, "read": 1, "write": 1, "create": 1},
        "WF - Sales Rep": {"if_owner": 1, "read": 1, "write": 1, "create": 1},
        "WF - Region Manager": {"read": 1, "write": 1, "create": 1},
        "WF - Accounts Manager": {"read": 1, "write": 1, "create": 1},
        "WF - General Manager": {"read": 1, "write": 1, "create": 1},
    }
    created = []
    for role, permissions in roles.items():
        filters = {"parent": "Issue", "role": role, "permlevel": 0}
        existing = frappe.db.exists("Custom DocPerm", filters)
        if existing:
            permission = frappe.get_doc("Custom DocPerm", existing)
        else:
            permission = frappe.new_doc("Custom DocPerm")
            permission.update(
                {
                    "parent": "Issue",
                    "parenttype": "DocType",
                    "parentfield": "permissions",
                    "role": role,
                    "permlevel": 0,
                }
            )
        permission.update(permissions)
        permission.save(ignore_permissions=True)
        created.append(role)
    frappe.clear_cache(doctype="Issue")
    frappe.db.commit()
    return created


def _recipients(issue):
    recipients = {issue.get("owner"), issue.get("raised_by")}
    recipients.discard(None)
    recipients.discard("")
    recipients.discard("Guest")
    recipients.discard(frappe.session.user)
    return [user for user in recipients if frappe.db.exists("User", user)]


def _notify(issue, subject):
    for user in _recipients(issue):
        frappe.get_doc(
            {
                "doctype": "Notification Log",
                "subject": subject,
                "for_user": user,
                "type": "Alert",
                "document_type": "Issue",
                "document_name": issue.name,
                "from_user": frappe.session.user,
            }
        ).insert(ignore_permissions=True)


def notify_issue_updated(doc, method=None):
    """Notify the memo owner on every later edit, with a special close message."""
    previous = doc.get_doc_before_save()
    if not previous:
        return

    title = doc.get("subject") or doc.name
    just_closed = doc.get("status") == "Closed" and previous.get("status") != "Closed"
    if just_closed:
        subject = f"تم إغلاق المذكرة {doc.name}: {title}"
    else:
        subject = f"تم تحديث المذكرة {doc.name}: {title}"
    _notify(doc, subject)


def notify_issue_comment(doc, method=None):
    """Notify the memo owner when another user adds a timeline comment."""
    if doc.get("reference_doctype") != "Issue" or not doc.get("reference_name"):
        return
    issue = frappe.get_doc("Issue", doc.reference_name)
    _notify(
        issue,
        f"تمت إضافة تعليق على المذكرة {issue.name}: {issue.get('subject') or ''}",
    )


def notify_issue_attachment(doc, method=None):
    """Notify the memo owner when another user attaches a file or photo."""
    if doc.get("attached_to_doctype") != "Issue" or not doc.get("attached_to_name"):
        return
    issue = frappe.get_doc("Issue", doc.attached_to_name)
    _notify(
        issue,
        f"تمت إضافة مرفق إلى المذكرة {issue.name}: {issue.get('subject') or ''}",
    )
