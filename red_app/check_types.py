def run():
    
    import frappe
    
    print("Checking Treasury:")
    print("Is Doctype?", frappe.db.exists("DocType", "Treasury"))
    print("Is Page?", frappe.db.exists("Page", "treasury"))
    print("Is Workspace?", frappe.db.exists("Workspace", "Treasury"))
    
    print("Checking Customer Visit:")
    print("Is Doctype?", frappe.db.exists("DocType", "Customer Visit"))
    print("Is Page?", frappe.db.exists("Page", "customer-visit"))
    print("Is Workspace?", frappe.db.exists("Workspace", "Customer Visit"))
    
    print("Checking Reports:")
    print("Is Page?", frappe.db.exists("Page", "reports"))
    print("Is Workspace?", frappe.db.exists("Workspace", "Reports"))
    