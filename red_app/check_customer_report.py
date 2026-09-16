def run():
    
    import frappe
    doc = frappe.get_doc("Report", "كشف حساب العميل")
    print("Report Type:", doc.report_type)
    print("Query:", doc.query)
    if hasattr(doc, 'report_script'):
        print("Script:", doc.report_script)
    