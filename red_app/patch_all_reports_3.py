def run():
    
    import frappe
    
    report_names = [
        "مبيعات المناديب",
        "تحصيل المناديب",
        "مبيعات المناديب بالعملاء",
        "تقرير تحصيل المندوبين بالعملاء",
        "قائمة أسعار الأصناف"
    ]
    
    for name in report_names:
        if frappe.db.exists("Report", name):
            report = frappe.get_doc("Report", name)
            old_script = report.report_script
            
            if "data = (" not in old_script:
                new_script = old_script.replace("data = []", "result_data = []")
                new_script = new_script.replace("data.append(", "result_data.append(")
                
                if "report_summary =" in new_script:
                    new_script += "\n\ndata = (columns, result_data, None, None, report_summary)"
                elif "chart =" in new_script:
                    new_script += "\n\ndata = (columns, result_data, None, chart, None)"
                else:
                    new_script += "\n\ndata = (columns, result_data, None, None, None)"
                
                report.report_script = new_script
                report.save(ignore_permissions=True)
                print("Patched:", name)
            else:
                print("Already patched:", name)
    
    frappe.db.commit()
    