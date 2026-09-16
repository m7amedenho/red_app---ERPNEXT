import frappe

def execute():
    frappe.init(site='app.alexasfor.com')
    frappe.connect()

    # Check Sales Order Custom Fields
    print("--- Sales Order Custom Fields ---")
    for f in frappe.get_all("Custom Field", filters={"dt": "Sales Order"}, fields=["fieldname", "label"]):
        print(f)
        
    print("\n--- Sales Invoice Custom Fields ---")
    for f in frappe.get_all("Custom Field", filters={"dt": "Sales Invoice"}, fields=["fieldname", "label"]):
        print(f)
        
    print("\n--- Client Scripts ---")
    for s in frappe.get_all("Client Script", filters={"dt": ["in", ["Sales Order", "Sales Invoice"]]}, fields=["name", "dt", "enabled"]):
        print(s)

    # Check if actual_qty exists in Sales Order Item and Sales Invoice Item
    print("\n--- Fields in Sales Order Item ---")
    so_fields = frappe.get_meta("Sales Order Item").fields
    print("actual_qty in SO Item:", any(f.fieldname == 'actual_qty' for f in so_fields))
    
    print("\n--- Fields in Sales Invoice Item ---")
    si_fields = frappe.get_meta("Sales Invoice Item").fields
    print("actual_qty in SI Item:", any(f.fieldname == 'actual_qty' for f in si_fields))

