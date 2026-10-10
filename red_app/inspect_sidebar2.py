
import frappe
import json

def execute():
    try:
        dt = "Workspace"
        # Since 'Workspace Sidebar' might just be the Workspace doctype or something else.
        # Let's search for any doctype containing 'sidebar'
        sidebar_doctypes = frappe.get_all("DocType", filters={"name": ["like", "%sidebar%"]}, pluck="name")
        out = {"sidebar_doctypes": sidebar_doctypes}
        
        print("===DATA_START===")
        print(json.dumps(out))
        print("===DATA_END===")

    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
