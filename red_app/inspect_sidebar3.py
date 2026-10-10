
import frappe
import json

def execute():
    try:
        dt = "Workspace Sidebar"
        meta = frappe.get_meta(dt)
        fields = [{"fieldname": df.fieldname, "fieldtype": df.fieldtype} for df in meta.fields]
        
        # Check an existing record
        records = frappe.get_all(dt, limit=1)
        sample = {}
        if records:
            doc = frappe.get_doc(dt, records[0].name)
            sample = doc.as_dict()
            
        out = {"fields": fields, "sample": sample}
        
        print("===DATA_START===")
        print(json.dumps(out, default=str))
        print("===DATA_END===")

    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
