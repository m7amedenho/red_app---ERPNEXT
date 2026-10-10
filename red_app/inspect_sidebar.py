
import frappe
import json

def execute():
    try:
        dt = "Workspace Sidebar"
        out = {}
        if frappe.db.exists("DocType", dt):
            meta = frappe.get_meta(dt)
            out['fields'] = [{"fieldname": df.fieldname, "fieldtype": df.fieldtype} for df in meta.fields]
            # Get some records
            records = frappe.get_all(dt, fields=["name"], limit=5)
            out['records'] = []
            for r in records:
                doc = frappe.get_doc(dt, r.name)
                out['records'].append(doc.as_dict())
        else:
            out['error'] = "DocType Workspace Sidebar not found."
            
        print("===DATA_START===")
        # Use default str for un-serializable objects (like datetime)
        print(json.dumps(out, default=str))
        print("===DATA_END===")

    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
