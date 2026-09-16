import frappe

def run():
    for report_name in ["كشف حساب العميل", "دفتر الأستاذ التفصيلي"]:
        try:
            doc = frappe.get_doc("Report", report_name)
            if doc.report_script:
                script = doc.report_script.replace("result = columns, data", "")
                doc.report_script = script
                doc.save(ignore_permissions=True)
                print(f"Removed result assignment from {report_name}")
        except Exception as e:
            print(f"Error on {report_name}: {e}")
    frappe.db.commit()
