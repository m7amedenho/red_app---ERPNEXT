
import frappe
import json

def execute():
    try:
        scripts = frappe.get_all("Server Script", fields=["name", "script"])
        out = []
        for s in scripts:
            # check if script mentions manager or reports_to or territory
            if "manager" in s.script.lower() or "reports_to" in s.script.lower() or "مدير" in s.script.lower():
                out.append({"name": s.name, "script": s.script})
                
        print("===DATA_START===")
        print(json.dumps(out))
        print("===DATA_END===")

    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
