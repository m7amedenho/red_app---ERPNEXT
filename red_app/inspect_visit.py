
import frappe
import json

def execute():
    try:
        meta = frappe.get_meta("Customer Visit")
        fields = [{"fieldname": df.fieldname, "label": df.label} for df in meta.fields if df.label]
        
        out = {
            "name": meta.name,
            "fields": fields
        }
        
        print("===DATA_START===")
        print(json.dumps(out))
        print("===DATA_END===")

    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
