
import frappe
import json

def execute():
    try:
        # Get standard 'Selling' or 'Accounts' workspace
        ws = frappe.get_all("Workspace", filters={"name": "Selling"}, fields=["content"])
        if ws:
            content = ws[0].content
        else:
            content = "Not Found"
            
        out = {
            "content": content
        }
        
        print("===DATA_START===")
        print(json.dumps(out))
        print("===DATA_END===")

    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
