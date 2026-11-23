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
        select distinct `tabCustomer`.name, `tabCustomer`.customer_name, `tabCustomer`.territory
          from `tabCustomer`
         where `tabCustomer`.disabled = 0
           and (
                exists (
                    select 1 from `tabCustomer Credit Limit` credit
                     where credit.parent = `tabCustomer`.name and credit.company = %(company)s
                )
                or exists (
                    select 1 from `tabParty Account` party_account
                     where party_account.parent = `tabCustomer`.name
                       and party_account.parenttype = 'Customer'
                       and party_account.company = %(company)s
                )
           )
           and (`tabCustomer`.name like %(txt)s or `tabCustomer`.customer_name like %(txt)s)
           {get_match_cond("Customer")}
         order by `tabCustomer`.customer_name, `tabCustomer`.name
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
        supplier_company_condition = "`tabSupplier`.custom_القطاع = %(company)s or"

    return frappe.db.sql(
        f"""
        select distinct `tabSupplier`.name, `tabSupplier`.supplier_name, `tabSupplier`.supplier_group
          from `tabSupplier`
         where `tabSupplier`.disabled = 0
           and (
                {supplier_company_condition}
                exists (
                    select 1 from `tabParty Account` party_account
                     where party_account.parent = `tabSupplier`.name
                       and party_account.parenttype = 'Supplier'
                       and party_account.company = %(company)s
                )
                or exists (
                    select 1 from `tabPurchase Invoice` purchase_invoice
                     where purchase_invoice.supplier = `tabSupplier`.name
                       and purchase_invoice.company = %(company)s
                )
           )
           and (`tabSupplier`.name like %(txt)s or `tabSupplier`.supplier_name like %(txt)s)
           {get_match_cond("Supplier")}
         order by `tabSupplier`.supplier_name, `tabSupplier`.name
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
        select `tabItem`.name, `tabItem`.item_name, `tabItem`.stock_uom
          from `tabItem`
         where `tabItem`.disabled = 0
           and `tabItem`.`{transaction_flag}` = 1
           and `tabItem`.custom_القطاع = %(company)s
           and (`tabItem`.name like %(txt)s or `tabItem`.item_name like %(txt)s)
           {get_match_cond("Item")}
         order by `tabItem`.item_name, `tabItem`.name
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
