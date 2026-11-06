"""Server-side Sales Team guarantees for mobile, Desk and integrations."""

import frappe
from frappe.utils import flt


def _rows_from_parent(doctype, name):
    return frappe.get_all(
        "Sales Team",
        filters={"parenttype": doctype, "parent": name},
        fields=["sales_person", "allocated_percentage"],
        order_by="idx asc",
    )


def _candidate_rows(doc):
    # Invoices created from an order must preserve the order's attribution.
    if doc.doctype == "Sales Invoice":
        sales_orders = []
        for item in doc.get("items") or []:
            if item.sales_order and item.sales_order not in sales_orders:
                sales_orders.append(item.sales_order)
        for sales_order in sales_orders:
            rows = _rows_from_parent("Sales Order", sales_order)
            if rows:
                return rows

    # Customer-level Sales Team is the next most authoritative source.
    if doc.get("customer"):
        rows = _rows_from_parent("Customer", doc.customer)
        if rows:
            return rows

        # Historical documents may predate customer-level attribution but
        # another order/invoice for the same customer can still establish a
        # reliable representative. Prefer the most recently modified one.
        for source_doctype in ("Sales Order", "Sales Invoice"):
            sources = frappe.get_all(
                source_doctype,
                filters={"customer": doc.customer},
                fields=["name"],
                order_by="modified desc",
                limit_page_length=20,
            )
            for source in sources:
                if source.name == doc.get("name"):
                    continue
                rows = _rows_from_parent(source_doctype, source.name)
                if rows:
                    return rows

        territory = frappe.db.get_value("Customer", doc.customer, "territory")
        if territory and frappe.get_meta("Territory").has_field(
            "custom_sales_person"
        ):
            sales_person = frappe.db.get_value(
                "Territory", territory, "custom_sales_person"
            )
            if sales_person:
                return [{"sales_person": sales_person, "allocated_percentage": 100}]

    # Finally resolve the document owner/current mobile user.
    user = doc.get("owner") or frappe.session.user
    sales_person = frappe.db.get_value("Sales Person", {"custom_user": user}, "name")
    if sales_person:
        return [{"sales_person": sales_person, "allocated_percentage": 100}]
    return []


def _is_sales_person_or_territory_manager(user):
    """Return whether the user is explicitly authorized as field sales staff."""
    if not user:
        return False

    # Sales Person records can remain linked to office users for historical or
    # reporting reasons. Enforce attribution based on the user's actual sales
    # roles used by the invoice workflow server script on this site.
    approval_roles = {
        "Field Sales Rep",
        "WF - Sales Rep",
        "Region Manager",
        "WF - Region Manager",
    }
    bypass_roles = {"WF - Accounts Manager", "WF - General Manager"}
    roles = set(frappe.get_roles(user))
    return (
        bool(approval_roles.intersection(roles))
        and not bool(bypass_roles.intersection(roles))
        and "office" not in user.lower()
    )


def ensure_sales_team(doc, method=None):
    customer = doc.get("customer")
    if customer:
        fields = ["disabled"]
        if frappe.get_meta("Customer").has_field("is_frozen"):
            fields.append("is_frozen")
        status = frappe.db.get_value("Customer", customer, fields, as_dict=True) or {}
        if status.get("disabled") or status.get("is_frozen"):
            frappe.throw(
                "لا يمكن إنشاء طلبية أو فاتورة لعميل معطل أو مجمد.",
                frappe.ValidationError,
            )
    # Opening invoices carry migrated balances, not sales activity. They must
    # not be attributed to a representative or counted as representative sales.
    if doc.doctype == "Sales Invoice" and doc.get("is_opening") == "Yes":
        return
    if doc.get("sales_team"):
        return
    rows = _candidate_rows(doc)
    if not rows:
        user = doc.get("owner") or frappe.session.user
        # Office, accounting, and other non-sales users may create invoices
        # without inventing a salesperson. Sales users still need attribution.
        if not _is_sales_person_or_territory_manager(user):
            return
        frappe.throw(
            "تعذر تحديد مندوب المبيعات. حدد Sales Team على العميل أو المستند قبل الحفظ.",
            frappe.ValidationError,
        )
    for row in rows:
        percentage = flt(row.get("allocated_percentage")) or 100
        doc.append(
            "sales_team",
            {
                "sales_person": row.get("sales_person"),
                "allocated_percentage": percentage,
                "allocated_amount": flt(doc.get("net_total")) * percentage / 100,
            },
        )


def backfill_sales_teams():
    """Idempotently add missing child rows, including submitted history."""
    result = {}
    for doctype in ("Sales Order", "Sales Invoice"):
        added = skipped = 0
        names = frappe.get_all(doctype, pluck="name", order_by="creation asc")
        for name in names:
            if frappe.db.exists(
                "Sales Team", {"parenttype": doctype, "parent": name}
            ):
                continue
            doc = frappe.get_doc(doctype, name)
            rows = _candidate_rows(doc)
            if not rows:
                skipped += 1
                continue
            for index, row in enumerate(rows, start=1):
                percentage = flt(row.get("allocated_percentage")) or 100
                child = frappe.new_doc("Sales Team")
                child.parenttype = doctype
                child.parentfield = "sales_team"
                child.parent = name
                child.idx = index
                child.sales_person = row.get("sales_person")
                child.allocated_percentage = percentage
                child.allocated_amount = flt(doc.get("net_total")) * percentage / 100
                child.db_insert()
            added += 1
        frappe.db.commit()
        result[doctype] = {"added": added, "skipped_no_source": skipped}
    return result
