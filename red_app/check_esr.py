def run():
    
    import frappe
    from frappe.core.doctype.report.report import Report
    
    print(frappe.__version__)
    import inspect
    print(inspect.getsource(Report.execute_script_report))
    