
import frappe
import json

def execute():
    try:
        out = {}
        if frappe.db.exists("DocType", "Workspace Shortcut"):
            meta_s = frappe.get_meta("Workspace Shortcut")
            out['shortcut_fields'] = [df.fieldname for df in meta_s.fields]
            out['shortcut_istable'] = meta_s.istable
            
        if frappe.db.exists("DocType", "Workspace Link"):
            meta_l = frappe.get_meta("Workspace Link")
            out['link_fields'] = [df.fieldname for df in meta_l.fields]
            out['link_istable'] = meta_l.istable
            
        print("===DATA_START===")
        print(json.dumps(out))
        print("===DATA_END===")

    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
