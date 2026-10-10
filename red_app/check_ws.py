
import frappe
import json

def execute():
    try:
        ws_name = "إدارة المناديب"
        exists = frappe.db.exists("Workspace", ws_name)
        if exists:
            doc = frappe.get_doc("Workspace", ws_name)
            print("WORKSPACE_EXISTS: YES")
            print("LINKS:", len(doc.links))
            print("SHORTCUTS:", len(doc.shortcuts))
        else:
            print("WORKSPACE_EXISTS: NO")
    except Exception as e:
        print("WORKSPACE_EXISTS: ERROR")
