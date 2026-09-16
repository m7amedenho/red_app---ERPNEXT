import frappe

def execute():
    frappe.init(site='app.alexasfor.com')
    frappe.connect()

    # 1. Update red_app/api.py to include get_customer_balance
    api_path = frappe.get_app_path('red_app', 'api.py')
    with open(api_path, 'a') as f:
        f.write('\n\n@frappe.whitelist()\ndef get_customer_balance(customer, company):\n    from erpnext.accounts.utils import get_balance_on\n    return get_balance_on(party_type="Customer", party=customer, company=company)\n')
    
    # 2. Update the Client Scripts to use red_app.api.get_customer_balance
    for doctype in ["Sales Order", "Sales Invoice"]:
        script_name = f"{doctype} Credit and Stock Check"
        if frappe.db.exists("Client Script", script_name):
            doc = frappe.get_doc("Client Script", script_name)
            doc.script = doc.script.replace("erpnext.accounts.utils.get_balance_on", "red_app.api.get_customer_balance")
            doc.save()
            print(f"Updated Client Script for {doctype}")
            
    frappe.db.commit()

