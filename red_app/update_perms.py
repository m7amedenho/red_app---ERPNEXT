
import frappe
import json

def execute():
    try:
        allowed_roles = ["Accounts Manager", "System Manager"]
        
        # Helper for Custom Role (Reports and Pages)
        def set_custom_role(ref_type, ref_name, roles):
            name = frappe.db.get_value("Custom Role", {ref_type.lower(): ref_name})
            if not name:
                doc = frappe.new_doc("Custom Role")
                doc.set(ref_type.lower(), ref_name)
            else:
                doc = frappe.get_doc("Custom Role", name)
                
            doc.roles = []
            for r in roles:
                doc.append("roles", {"role": r})
            
            doc.save(ignore_permissions=True)
            
        # 1. Restrict Reports
        reports = [
            "Profit and Loss Statement",
            "Balance Sheet",
            "Trial Balance",
            "Trial Balance (Simple)",
            "Trial Balance for Party",
            "Gross Profit",
            "Gross and Net Profit Report",
            "Profitability Analysis",
            "Project Profitability",
            "ربحية الصنف",
            "ربحية العميل",
            "ربحية مندوب"
        ]
        
        for r in reports:
            if frappe.db.exists("Report", r):
                set_custom_role("Report", r, allowed_roles)
                
        # 2. Restrict Chart of Accounts Page (accounting-tree)
        if frappe.db.exists("Page", "accounting-tree"):
            set_custom_role("Page", "accounting-tree", allowed_roles)
            
        # 3. Restrict Accounts Settings Doctype
        # Delete existing custom docperms
        frappe.db.sql("delete from `tabCustom DocPerm` where parent = 'Accounts Settings'")
        
        for role in allowed_roles:
            doc = frappe.new_doc("Custom DocPerm")
            doc.parent = "Accounts Settings"
            doc.role = role
            doc.read = 1
            doc.write = 1
            doc.create = 1
            doc.report = 1
            doc.export = 1
            doc.print = 1
            doc.email = 1
            doc.share = 1
            doc.insert(ignore_permissions=True)
            
        # 4. Restrict Account Doctype (Create/Write/Delete) - Read stays for everyone else who had it
        # We'll just override Create, Write, Delete to Accounts Manager and System Manager
        # Actually, to override standard permissions, we must copy all standard permissions into Custom DocPerm
        # Then modify them.
        # It's safer to just let standard ERPNext handle Account doctype read/write (it's already restricted to Accounts Manager)
        # But to be completely sure, we can fetch standard permissions, insert as custom, and remove write/create for others.
        from frappe.core.page.permission_manager.permission_manager import reset, add, update, remove
        
        # Reset to standard first
        reset("Accounts Settings")
        
        # Then remove all except Accounts Manager and System Manager
        perms = frappe.get_all("DocPerm", filters={"parent": "Accounts Settings"}, fields=["name", "role"])
        for p in perms:
            if p.role not in allowed_roles:
                frappe.db.sql("delete from tabDocPerm where name = %s", p.name)
        
        # For Account doctype, remove write/create/delete from anyone other than allowed_roles
        perms = frappe.get_all("DocPerm", filters={"parent": "Account"}, fields=["name", "role", "write", "create", "delete"])
        for p in perms:
            if p.role not in allowed_roles and (p.write or p.create or p.delete):
                frappe.db.set_value("DocPerm", p.name, {"write": 0, "create": 0, "delete": 0})
                
        frappe.db.commit()
        frappe.clear_cache()
        print("===PERMISSIONS_UPDATED===")

    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
