def run():
    
    import frappe
    meta = frappe.get_meta('Workflow')
    fields = [f.fieldname for f in meta.fields]
    print("Workflow fields:", fields)
    