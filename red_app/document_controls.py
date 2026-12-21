import frappe
from frappe import _
from frappe.utils import flt


PAPER_INVOICE_FIELD = "custom_رقم_الفاتورة_الورقية"
PURCHASE_INVOICE_NUMBER_FIELD = "bill_no"


def install():
    """Install mandatory, globally unique invoice-number controls."""
    return {
        "sales_invoice": _install_sales_invoice_number(),
        "purchase_invoice": _install_purchase_invoice_number(),
    }


def _install_sales_invoice_number():
    """Keep the paper Sales Invoice number mandatory and database-unique."""
    custom_field_name = f"Sales Invoice-{PAPER_INVOICE_FIELD}"
    if not frappe.db.exists("Custom Field", custom_field_name):
        return {"updated": False, "reason": "field_missing"}

    duplicates = frappe.db.sql(
        f"""
        select `{PAPER_INVOICE_FIELD}` as paper_number, count(*) as duplicate_count
          from `tabSales Invoice`
         where coalesce(trim(`{PAPER_INVOICE_FIELD}`), '') != ''
         group by `{PAPER_INVOICE_FIELD}`
        having count(*) > 1
         limit 10
        """,
        as_dict=True,
    )
    field = frappe.get_doc("Custom Field", custom_field_name)
    changed = False
    if not field.reqd:
        field.reqd = 1
        changed = True
    if not duplicates and not field.unique:
        field.unique = 1
        changed = True
    if changed:
        field.flags.ignore_permissions = True
        field.save()
    frappe.clear_cache(doctype="Sales Invoice")
    return {
        "updated": changed,
        "required": 1,
        "unique": int(not bool(duplicates)),
        "duplicate_numbers": [row.paper_number for row in duplicates],
    }


def _install_purchase_invoice_number():
    duplicates = frappe.db.sql(
        """
        select `bill_no` as invoice_number, count(*) as duplicate_count
          from `tabPurchase Invoice`
         where coalesce(trim(`bill_no`), '') != ''
         group by `bill_no`
        having count(*) > 1
         limit 10
        """,
        as_dict=True,
    )

    # Unique indexes allow several NULL values, but not several empty strings.
    frappe.db.sql("update `tabPurchase Invoice` set `bill_no` = null where trim(coalesce(`bill_no`, '')) = ''")
    _set_docfield_property("Purchase Invoice", PURCHASE_INVOICE_NUMBER_FIELD, "reqd", "1", "Check")

    if not duplicates:
        _set_docfield_property("Purchase Invoice", PURCHASE_INVOICE_NUMBER_FIELD, "unique", "1", "Check")
        unique_index = frappe.db.sql(
            "show index from `tabPurchase Invoice` where `Non_unique` = 0 and `Column_name` = 'bill_no'",
            as_dict=True,
        )
        if not unique_index:
            frappe.db.add_unique("Purchase Invoice", [PURCHASE_INVOICE_NUMBER_FIELD])

    frappe.clear_cache(doctype="Purchase Invoice")
    return {
        "required": 1,
        "unique": int(not bool(duplicates)),
        "duplicate_numbers": [row.invoice_number for row in duplicates],
    }


def _set_docfield_property(doctype, fieldname, property_name, value, property_type):
    name = f"{doctype}-{fieldname}-{property_name}"
    if frappe.db.exists("Property Setter", name):
        setter = frappe.get_doc("Property Setter", name)
    else:
        setter = frappe.new_doc("Property Setter")
        setter.name = name
        setter.doc_type = doctype
        setter.doctype_or_field = "DocField"
        setter.field_name = fieldname
        setter.property = property_name

    setter.value = value
    setter.property_type = property_type
    setter.flags.ignore_permissions = True
    setter.save()


def validate_paper_invoice_number(doc, method=None):
    """Enforce the paper number for Desk, API and mobile-created invoices."""
    value = (doc.get(PAPER_INVOICE_FIELD) or "").strip() or _opening_default_number(doc)
    if not value:
        frappe.throw(_("Paper Invoice Number is required."))

    doc.set(PAPER_INVOICE_FIELD, value)
    duplicate = frappe.db.get_value(
        "Sales Invoice",
        {
            PAPER_INVOICE_FIELD: value,
            "name": ["!=", doc.name or ""],
            # A cancelled invoice frees its number, so amending it can reuse the number.
            "docstatus": ["!=", 2],
        },
        "name",
    )
    if duplicate:
        frappe.throw(
            _("Paper Invoice Number {0} is already used on Sales Invoice {1}.").format(
                frappe.bold(value), frappe.bold(duplicate)
            )
        )


def _opening_default_number(doc):
    """Opening invoices (e.g. from the Opening Invoice Creation Tool) carry no paper or
    supplier number: number them after the invoice itself, which is already unique."""
    if doc.get("is_opening") != "Yes":
        return ""
    # On insert Frappe names the document before validate runs; skip unsaved "new-..." drafts.
    name = str(doc.name or "")
    return "" if not name or name.startswith("new-") else name


def validate_purchase_invoice_number(doc, method=None):
    """Require a supplier invoice number and keep it globally unique."""
    value = (doc.get(PURCHASE_INVOICE_NUMBER_FIELD) or "").strip() or _opening_default_number(doc)
    if not value:
        frappe.throw(_("Supplier Invoice Number is required."))

    doc.set(PURCHASE_INVOICE_NUMBER_FIELD, value)
    duplicate = frappe.db.get_value(
        "Purchase Invoice",
        {
            PURCHASE_INVOICE_NUMBER_FIELD: value,
            "name": ["!=", doc.name or ""],
            # A cancelled invoice frees its number, so amending it can reuse the number.
            "docstatus": ["!=", 2],
        },
        "name",
    )
    if duplicate:
        frappe.throw(
            _("Supplier Invoice Number {0} is already used on Purchase Invoice {1}.").format(
                frappe.bold(value), frappe.bold(duplicate)
            )
        )


def validate_customer_credit_policy(doc, method=None):
    """Reject invoices that create debt when the customer has no positive credit limit."""
    if doc.get("is_return") or not doc.get("customer") or not doc.get("company"):
        return
    # Opening invoices carry balances that already exist; they are not new credit sales.
    if doc.get("is_opening") == "Yes":
        return

    unpaid_amount = _get_unpaid_base_amount(doc)
    if unpaid_amount <= 0.01:
        return

    from erpnext.selling.doctype.customer.customer import get_credit_limit

    credit_limit = flt(get_credit_limit(doc.customer, doc.company))
    if credit_limit > 0:
        return

    currency = frappe.db.get_value("Company", doc.company, "default_currency") or ""
    frappe.throw(
        _(
            "Customer {0} has no approved credit limit. This invoice would leave {1} {2} unpaid. "
            "Record full payment on the invoice or set an approved credit limit for this company."
        ).format(
            frappe.bold(doc.customer),
            frappe.bold(f"{unpaid_amount:,.2f}"),
            currency,
        ),
        title=_("Credit Sale Not Allowed"),
    )


def _get_unpaid_base_amount(doc):
    """Estimate the debt this draft adds, in company currency."""
    total = flt(doc.get("base_rounded_total"))
    if not total or doc.get("disable_rounded_total"):
        total = flt(doc.get("base_grand_total"))

    paid = flt(doc.get("base_paid_amount")) if doc.get("is_pos") else 0.0
    write_off = flt(doc.get("base_write_off_amount"))
    conversion_rate = flt(doc.get("conversion_rate")) or 1.0
    advance = flt(doc.get("total_advance")) * conversion_rate
    return max(total - paid - write_off - advance, 0.0)
