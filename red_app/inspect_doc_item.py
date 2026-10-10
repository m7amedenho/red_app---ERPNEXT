
import frappe
import json

def execute():
    try:
        meta = frappe.get_meta("Document Item")
        fields = [{"fieldname": df.fieldname, "fieldtype": df.fieldtype, "label": df.label, "options": df.options} for df in meta.fields]
        
        out = {
            "name": meta.name,
            "istable": meta.istable,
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
