import frappe
from frappe.utils import flt

@frappe.whitelist()
def get_pending_transfers(sales_person):
    entries = frappe.get_all(
        "Stock Entry",
        filters=[
            ["custom_sales_rep", "=", sales_person],
            ["custom_is_received", "=", 0],
            ["docstatus", "=", 1],
        ],
        fields=["name", "posting_date", "to_warehouse"],
        limit_page_length=50,
        ignore_permissions=True,
        order_by="posting_date desc, modified desc",
    )
    for entry in entries:
        entry["items"] = frappe.get_all(
            "Stock Entry Detail",
            filters={"parent": entry["name"]},
            fields=["item_code", "item_name", "qty", "uom", "transfer_qty"]
        )
    return entries

@frappe.whitelist()
def get_customer_financial_summary(customer=None, party=None, company=None):
    from erpnext.selling.doctype.customer.customer import get_credit_limit
    from erpnext.accounts.utils import get_balance_on

    cust = customer or party
    if not cust:
        return {
            "credit_limit": 0.0,
            "outstanding_amount": 0.0,
            "remaining_credit": 0.0,
        }

    if not company:
        company = frappe.defaults.get_user_default("Company") or frappe.db.get_default("company")

    credit_limit = flt(get_credit_limit(cust, company))
    outstanding = flt(get_balance_on(party_type="Customer", party=cust, company=company))
    remaining = (credit_limit - outstanding) if credit_limit > 0 else 0.0

    return {
        "credit_limit": credit_limit,
        "outstanding_amount": outstanding,
        "remaining_credit": remaining,
    }

@frappe.whitelist()
def get_customer_balance(customer=None, party=None, company=None, party_type="Customer"):
    from erpnext.accounts.utils import get_balance_on
    cust = customer or party
    if not company:
        company = frappe.defaults.get_user_default("Company") or frappe.db.get_default("company")
    return flt(get_balance_on(party_type="Customer", party=cust, company=company))

@frappe.whitelist()
def confirm_material_receipt(stock_entry_name, items=None):
    import json
    from erpnext.stock.doctype.stock_entry.stock_entry import make_stock_in_entry
    
    draft = make_stock_in_entry(stock_entry_name)
    doc = frappe.get_doc(draft)
    doc.set_posting_time = 1
    doc.posting_date = frappe.utils.today()
    
    if items:
        if isinstance(items, str):
            items = json.loads(items)
        qty_map = {i.get("item_code"): float(i.get("qty")) for i in items}
        for row in doc.items:
            if row.item_code in qty_map:
                row.qty = qty_map[row.item_code]
                row.transfer_qty = row.qty
    
    doc.insert(ignore_permissions=True)
    doc.submit()
    
    frappe.db.set_value("Stock Entry", stock_entry_name, "custom_is_received", 1)
    
    notify_receipt_roles(doc, stock_entry_name)
    
    return doc.name

def notify_receipt_roles(doc, source_name):
    roles = ["Stock Manager", "Accounts Manager"]
    users_to_notify = set()
    
    for role in roles:
        users = frappe.get_all("Has Role", filters={"role": role, "parenttype": "User"}, fields=["parent"])
        users_to_notify.update(u.parent for u in users)
    
    source_doc = frappe.get_doc("Stock Entry", source_name)
    sales_rep = source_doc.custom_sales_rep
    if sales_rep:
        territories = frappe.get_all("Territory", filters={"custom_sales_person": sales_rep}, fields=["name", "territory_manager"])
        for t in territories:
            if t.territory_manager:
                users_to_notify.add(t.territory_manager)
            parent_territory = frappe.db.get_value("Territory", t.name, "parent_territory")
            if parent_territory:
                parent_manager = frappe.db.get_value("Territory", parent_territory, "territory_manager")
                if parent_manager:
                    users_to_notify.add(parent_manager)
                
    subject = f"استلام مواد: تم استلام الشحنة {source_name} بنجاح"
    for user in users_to_notify:
        if user == frappe.session.user:
            continue
        frappe.get_doc({
            "doctype": "Notification Log",
            "subject": subject,
            "for_user": user,
            "type": "Alert",
            "document_type": "Stock Entry",
            "document_name": doc.name
        }).insert(ignore_permissions=True)

@frappe.whitelist()
def get_completed_transfers(sales_person):
    entries = frappe.get_all(
        "Stock Entry",
        filters=[
            ["custom_sales_rep", "=", sales_person],
            ["custom_is_received", "=", 1],
            ["docstatus", "=", 1],
        ],
        fields=["name", "posting_date", "to_warehouse"],
        limit_page_length=50,
        ignore_permissions=True,
        order_by="posting_date desc, modified desc",
    )
    for entry in entries:
        entry["items"] = frappe.get_all(
            "Stock Entry Detail",
            filters={"parent": entry["name"]},
            fields=["item_code", "item_name", "qty", "uom", "transfer_qty"]
        )
    return entries
