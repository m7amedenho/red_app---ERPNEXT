
import frappe

def execute():
    try:
        # Tables to wipe out to clear transactions
        tables = [
            "GL Entry",
            "Stock Ledger Entry",
            "Payment Ledger Entry",
            "Sales Invoice",
            "Sales Invoice Item",
            "Sales Invoice Advance",
            "Sales Invoice Payment",
            "Stock Entry",
            "Stock Entry Detail",
            "Material Request",
            "Material Request Item",
            "Payment Entry",
            "Payment Entry Reference",
            "Journal Entry",
            "Journal Entry Account",
            "Repost Item Valuation",
            "Serial and Batch Bundle",
            "Stock Ledger Entry",
            "Batch"
        ]
        
        frappe.db.set_value("Accounts Settings", None, "delete_linked_ledger_entries", 1)
        
        for table in tables:
            frappe.db.sql(f"DELETE FROM `tab{table}`")
            
        frappe.db.commit()
        print("===WIPE_SUCCESS===")
        
    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
