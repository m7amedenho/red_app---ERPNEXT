import frappe

def run():
    doc = frappe.get_doc("Report", "كشف حساب العميل")
    # Remove the import line which is prohibited in safe_exec
    script = doc.report_script.replace('from frappe.utils import flt\n', '')
    doc.report_script = script
    doc.save(ignore_permissions=True)
    frappe.db.commit()
