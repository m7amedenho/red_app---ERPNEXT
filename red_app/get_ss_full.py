
import frappe
import json

def execute():
    try:
        doc = frappe.get_doc("Server Script", "الأتمتة الشاملة لطلبات المبيعات")
        with open("/home/redtch/redtch/so_server_script_full.json", "w", encoding="utf-8") as f:
            f.write(json.dumps({"script": doc.script}))
    except Exception as e:
        pass
