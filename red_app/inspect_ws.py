
import frappe
import json

def execute():
    try:
        meta = frappe.get_meta("Workspace")
        fields = [df.fieldname for df in meta.fields]
        
        # Check if the workspace "إدارة المناديب" already exists
        exists = frappe.db.exists("Workspace", "إدارة المناديب") or frappe.db.exists("Workspace", "Sales Representative Management")
        
        out = {
            "workspace_fields": fields,
            "exists": exists
        }
        
        print("===DATA_START===")
        print(json.dumps(out))
        print("===DATA_END===")

    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
