def run():
    
    import frappe
    meta = frappe.get_meta("Report")
    fields = [f.fieldname for f in meta.fields if "script" in f.fieldname or "code" in f.fieldname]
    print("Script fields in Report:", fields)
    