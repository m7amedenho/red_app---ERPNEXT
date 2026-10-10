
import frappe
import json

def execute():
    try:
        ws = frappe.get_doc("Workspace", "Selling")
        out = {
            "shortcuts_len": len(ws.shortcuts),
            "links_len": len(ws.links),
            "shortcuts": [d.label or d.link_to for d in ws.shortcuts][:3],
            "links": [d.label or d.link_to for d in ws.links][:3],
        }
        
        print("===DATA_START===")
        print(json.dumps(out))
        print("===DATA_END===")

    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
