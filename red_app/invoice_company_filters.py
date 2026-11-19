import frappe
from frappe.desk.reportview import get_match_cond


def _company(filters):
    if isinstance(filters, str):
        filters = frappe.parse_json(filters)
    return (filters or {}).get("company")


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def customer_query(doctype, txt, searchfield, start, page_len, filters):
    company = _company(filters)
    if not company:
        return []

    return frappe.db.sql(
        f"""
        select distinct customer.name, customer.customer_name, customer.territory
          from `tabCustomer` customer
         where customer.disabled = 0
           and (
                exists (
                    select 1 from `tabCustomer Credit Limit` credit
                     where credit.parent = customer.name and credit.company = %(company)s
                )
                or exists (
                    select 1 from `tabParty Account` party_account
                     where party_account.parent = customer.name
                       and party_account.parenttype = 'Customer'
                       and party_account.company = %(company)s
                )
           )
           and (customer.name like %(txt)s or customer.customer_name like %(txt)s)
           {get_match_cond("Customer")}
         order by customer.customer_name, customer.name
         limit %(start)s, %(page_len)s
        """,
        {"company": company, "txt": f"%{txt}%", "start": start, "page_len": page_len},
    )


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def supplier_query(doctype, txt, searchfield, start, page_len, filters):
    company = _company(filters)
    if not company:
        return []

    supplier_company_condition = ""
    if frappe.get_meta("Supplier").has_field("custom_القطاع"):
        supplier_company_condition = "supplier.custom_القطاع = %(company)s or"

    return frappe.db.sql(
        f"""
        select distinct supplier.name, supplier.supplier_name, supplier.supplier_group
          from `tabSupplier` supplier
         where supplier.disabled = 0
           and (
                {supplier_company_condition}
                exists (
                    select 1 from `tabParty Account` party_account
                     where party_account.parent = supplier.name
                       and party_account.parenttype = 'Supplier'
                       and party_account.company = %(company)s
                )
                or exists (
                    select 1 from `tabPurchase Invoice` purchase_invoice
                     where purchase_invoice.supplier = supplier.name
                       and purchase_invoice.company = %(company)s
                )
           )
           and (supplier.name like %(txt)s or supplier.supplier_name like %(txt)s)
           {get_match_cond("Supplier")}
         order by supplier.supplier_name, supplier.name
         limit %(start)s, %(page_len)s
        """,
        {"company": company, "txt": f"%{txt}%", "start": start, "page_len": page_len},
    )


def _item_query(doctype, txt, start, page_len, filters, transaction_flag):
    company = _company(filters)
    if not company:
        return []

    return frappe.db.sql(
        f"""
        select item.name, item.item_name, item.stock_uom
          from `tabItem` item
         where item.disabled = 0
           and item.`{transaction_flag}` = 1
           and item.custom_القطاع = %(company)s
           and (item.name like %(txt)s or item.item_name like %(txt)s)
           {get_match_cond("Item")}
         order by item.item_name, item.name
         limit %(start)s, %(page_len)s
        """,
        {"company": company, "txt": f"%{txt}%", "start": start, "page_len": page_len},
    )


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def sales_item_query(doctype, txt, searchfield, start, page_len, filters):
    return _item_query(doctype, txt, start, page_len, filters, "is_sales_item")


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def purchase_item_query(doctype, txt, searchfield, start, page_len, filters):
    return _item_query(doctype, txt, start, page_len, filters, "is_purchase_item")
