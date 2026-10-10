
import frappe

def execute():
    try:
        allowed_roles = ["Accounts Manager"]
        
        # Helper for Custom Role (Reports and Pages)
        def set_custom_role(ref_type, ref_name, roles):
            name = frappe.db.get_value("Custom Role", {ref_type.lower(): ref_name})
            if name:
                doc = frappe.get_doc("Custom Role", name)
                doc.roles = []
            else:
                doc = frappe.new_doc("Custom Role")
                doc.set(ref_type.lower(), ref_name)
                
            for r in roles:
                doc.append("roles", {"role": r})
            doc.save(ignore_permissions=True)
            
        missed_reports = [
            "Cash Flow",
            "Consolidated Financial Statement",
            "Custom Financial Statement"
        ]
        
        for r in missed_reports:
            if frappe.db.exists("Report", r):
                set_custom_role("Report", r, allowed_roles)
                
        # Financial Report Template Doctype
        dt = "Financial Report Template"
        if frappe.db.exists("DocType", dt):
            # Delete any custom docperms
            frappe.db.sql("delete from `tabCustom DocPerm` where parent = %s", dt)
            doc = frappe.new_doc("Custom DocPerm")
            doc.parent = dt
            doc.role = allowed_roles[0]
            doc.read = 1
            doc.write = 1
            doc.create = 1
            doc.delete = 1
            doc.report = 1
            doc.export = 1
            doc.print = 1
            doc.email = 1
            doc.share = 1
            doc.insert(ignore_permissions=True)
            
            # Remove standard docperms for other roles
            perms = frappe.get_all("DocPerm", filters={"parent": dt}, fields=["name", "role"])
            for p in perms:
                if p.role not in allowed_roles:
                    frappe.db.sql("delete from tabDocPerm where name = %s", p.name)
                    
        frappe.db.commit()
        frappe.clear_cache()
        print("===MISSED_ITEMS_RESTRICTED===")

    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
