
import frappe
import json

def execute():
    try:
        # Check Client Scripts for Sales Order
        client_scripts = frappe.get_all("Client Script", filters={"dt": "Sales Order"}, fields=["name", "script", "enabled"])
        
        # Check Server Scripts for Sales Order
        server_scripts = frappe.get_all("Server Script", filters={"reference_doctype": "Sales Order"}, fields=["name", "script", "disabled"])
        
        out = {
            "client_scripts": client_scripts,
            "server_scripts": server_scripts
        }
        
        print("===DATA_START===")
        print(json.dumps(out))
        print("===DATA_END===")

    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
