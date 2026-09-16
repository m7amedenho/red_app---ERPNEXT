def run():
    
    import frappe
    
    print("DocType?", frappe.db.exists("DocType", "التقارير"))
    print("Page?", frappe.db.exists("Page", "التقارير"))
    print("Workspace?", frappe.db.exists("Workspace", "التقارير"))
    print("Report?", frappe.db.exists("Report", "التقارير"))
    