import frappe

def run():
    doc = frappe.get_doc("Report", "كشف حساب العميل")
    script = doc.report_script.replace("flt(", "float(")
    doc.report_script = script
    doc.save(ignore_permissions=True)
    frappe.db.commit()
