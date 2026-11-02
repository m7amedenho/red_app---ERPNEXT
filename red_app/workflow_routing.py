"""Route custom approvals only for documents created by the field-sales team."""

import frappe


SALES_REP_ROLES = {"WF - Sales Rep", "Field Sales Rep"}
REGION_MANAGER_ROLES = {"WF - Region Manager", "Region Manager"}

DRAFT = "مسودة"
REGION_PENDING = "في انتظار مدير المنطقة"


def creator_level(user):
    """Return the field-sales authority level for ``user``, if any.

    A region manager can also carry a sales-rep role.  Manager authority must
    win so their own documents do not restart at the representative step.
    Office, accounts, general-management and all other users intentionally
    return ``None``.
    """
    if not user or user == "Guest" or "office" in user.lower():
        return None
    roles = set(frappe.get_roles(user))
    # Accounts and company managers must never start their own documents in
    # the sales approval path, even if legacy role assignments overlap.
    if roles.intersection({"WF - Accounts Manager", "WF - General Manager"}):
        return None
    if roles.intersection(REGION_MANAGER_ROLES):
        return "region_manager"
    if roles.intersection(SALES_REP_ROLES):
        return "sales_rep"
    return None


def is_new_document(doc):
    """Detect new REST/Desk documents before insertion reliably."""
    return not doc.name or not frappe.db.exists(doc.doctype, doc.name)


def route_document(doc, method=None):
    """Apply or bypass the custom workflow according to document ownership.

    Routing is based on the creator, not the user currently saving the
    document.  Consequently an accounts manager can approve a rep's document,
    while documents created by accounts/office users remain on ERPNext's
    normal save/submit path.
    """
    level = creator_level(doc.owner)
    if level is None:
        doc.flags.ignore_workflow = True
        # New office documents must not retain the workflow's automatic
        # initial state. Existing field documents are never routed here.
        if is_new_document(doc):
            doc.workflow_state = None
        return

    if not is_new_document(doc):
        return

    doc.workflow_state = REGION_PENDING if level == "region_manager" else DRAFT


def uses_custom_workflow(doc):
    return creator_level(doc.owner) is not None
