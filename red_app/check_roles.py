
import frappe
import json

def execute():
    try:
        roles = frappe.get_all("Role", filters={"name": ["like", "Account%Man%"]}, pluck="name")
        out = {"roles": roles}
        
        print("===DATA_START===")
        print(json.dumps(out))
        print("===DATA_END===")

    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
