def run():
    
    import frappe
    actions = frappe.get_all('Workflow Action Master', fields=['name'])
    for a in actions:
        print(a.name)
    