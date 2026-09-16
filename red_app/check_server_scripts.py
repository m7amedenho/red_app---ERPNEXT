def run():
    
    import frappe
    scripts = frappe.get_all('Server Script', filters={'disabled': 0}, fields=['name', 'script_type', 'reference_doctype', 'script'])
    for s in scripts:
        if 'Sales Order' in (s.reference_doctype or '') or 'email' in (s.script or '').lower() or 'رسالة' in (s.script or ''):
            print("====== SERVER SCRIPT: " + s.name + " ======")
            print("Type:", s.script_type)
            print("DocType:", s.reference_doctype)
            print(s.script)
    