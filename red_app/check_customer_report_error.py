def run():
    
    import frappe
    report = frappe.get_doc("Report", "كشف حساب العميل")
    print(report.report_script)
    