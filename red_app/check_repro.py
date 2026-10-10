
import frappe

def run():
    doc = frappe.get_doc("Sales Invoice", "ACC-SINV-2026-00010")
    print(f"Final State in DB: {doc.workflow_state}")
