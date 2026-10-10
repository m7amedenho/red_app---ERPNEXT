
import frappe
import json

def execute():
    try:
        # 1. Delete Sales Invoices from nahda to clear transactions
        invoices = frappe.get_all("Sales Invoice", filters={"docstatus": ("!=", 2)})
        for inv in invoices:
            doc = frappe.get_doc("Sales Invoice", inv.name)
            if doc.docstatus == 1:
                doc.cancel()
            frappe.delete_doc("Sales Invoice", inv.name)

        frappe.db.commit()

        # 2. Check Rashad Saeed user permissions
        rashad = frappe.db.get_value("User", {"full_name": ["like", "%رشاد سعيد%"]}, "name")
        
        perms = []
        if rashad:
            perms = frappe.get_all("User Permission", filters={"user": rashad}, fields=["allow", "for_value"])
            
        out = {
            "deleted_invoices_count": len(invoices),
            "rashad_email": rashad,
            "rashad_permissions": perms
        }
        
        print("===DATA_START===")
        print(json.dumps(out))
        print("===DATA_END===")

    except Exception as e:
        print("===ERROR_START===")
        print(str(e))
        import traceback
        print(traceback.format_exc())
        print("===ERROR_END===")
