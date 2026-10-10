
import frappe
import json

def execute():
    try:
        doc = frappe.get_doc("Server Script", "Notification Sales Order")
        with open("/home/redtch/redtch/so_server_script.json", "w", encoding="utf-8") as f:
            f.write(json.dumps({"script": doc.script}))
    except Exception as e:
        pass
