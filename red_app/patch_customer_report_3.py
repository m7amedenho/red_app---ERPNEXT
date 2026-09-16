def run():
    
    import frappe
    
    report = frappe.get_doc("Report", "كشف حساب العميل")
    old_script = report.report_script
    
    if "data = (" not in old_script:
        # Rename data to result_data everywhere
        new_script = old_script.replace("data = []", "result_data = []")
        new_script = new_script.replace("data.append(", "result_data.append(")
        
        # Add data = (columns, result_data, ...) at the end
        new_script += "\n\ndata = (columns, result_data, None, None, report_summary)"
        
        report.report_script = new_script
        report.save(ignore_permissions=True)
        frappe.db.commit()
        print("Report script updated successfully.")
    else:
        print("Already updated.")
    