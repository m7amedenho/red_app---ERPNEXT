import frappe

RESTRICTED_USERS = {"audit.office@redtch.com", "p.office@redtch.com"}
COMPANY_CUSTOMER_TERRITORY = "\u0639\u0645\u0644\u0627\u0621 \u0627\u0644\u0634\u0631\u0643\u0629"


def restricted_territories():
    territory = frappe.db.get_value(
        "Territory", COMPANY_CUSTOMER_TERRITORY, ["lft", "rgt", "is_group"], as_dict=True
    )
    if not territory:
        return []
    if not territory.is_group:
        return [COMPANY_CUSTOMER_TERRITORY]
    return frappe.get_all(
        "Territory",
        filters=[["lft", ">=", territory.lft], ["rgt", "<=", territory.rgt]],
        pluck="name",
    )


def customer_query(user=None):
    user = user or frappe.session.user
    if user not in RESTRICTED_USERS:
        return None
    territories = restricted_territories()
    if not territories:
        return "1=0"
    values = ", ".join(frappe.db.escape(value) for value in territories)
    return f"`tabCustomer`.`territory` in ({values})"


def customer_has_permission(doc, user=None, permission_type=None):
    user = user or frappe.session.user
    if user not in RESTRICTED_USERS or doc is None:
        return True
    if isinstance(doc, str):
        territory = frappe.db.get_value("Customer", doc, "territory")
    else:
        if getattr(doc, "is_new", lambda: False)():
            return True
        territory = doc.get("territory") if hasattr(doc, "get") else None
    return bool(territory and territory in set(restricted_territories()))
