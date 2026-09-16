def run():
    
    import frappe
    roles = frappe.get_all('Role', filters={'disabled': 0}, fields=['name'])
    print("=== ROLES IN SYSTEM ===")
    for r in roles:
        print(r.name)
    