def run():
    
    import frappe
    from frappe.core.doctype.report.report import Report
    
    import inspect
    print(inspect.getsource(Report.execute_script))
    