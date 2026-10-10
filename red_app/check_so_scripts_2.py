
import frappe
import json

def execute():
    try:
        client_scripts = frappe.get_all("Client Script", filters={"dt": "Sales Order"}, fields=["name", "script", "enabled"])
        server_scripts = frappe.get_all("Server Script", filters={"reference_doctype": "Sales Order"}, fields=["name", "script", "disabled"])
        
        out = {
            "client_scripts": client_scripts,
            "server_scripts": server_scripts
        }
        
        with open("/home/redtch/redtch/so_scripts.json", "w", encoding="utf-8") as f:
            f.write(json.dumps(out, indent=4))

    except Exception as e:
        import traceback
        with open("/home/redtch/redtch/so_scripts_err.txt", "w", encoding="utf-8") as f:
            f.write(traceback.format_exc())
