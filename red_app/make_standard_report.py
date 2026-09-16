def run():
    
    import frappe
    doc = frappe.get_doc("Report", "كشف حساب العميل")
    doc.is_standard = "Yes"
    doc.module = "red_app"
    doc.save(ignore_permissions=True)
    frappe.db.commit()
    print("Converted to standard report. Module:", doc.module)
    