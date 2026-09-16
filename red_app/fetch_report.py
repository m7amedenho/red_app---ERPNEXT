import frappe

def run():
    doc = frappe.get_doc("Report", "كشف حساب العميل")
    print("=== REPORT ===")
    print(doc.query)
    print("=== ADD TOTAL ROW ===")
    print(doc.add_total_row)
