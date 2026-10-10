
import frappe
import json

def execute():
    try:
        module = 'Red App'
        
        doctypes = frappe.get_all("DocType", filters={"module": module, "custom": 0}, pluck="name")
        custom_doctypes = frappe.get_all("DocType", filters={"module": module, "custom": 1}, pluck="name")
        reports = frappe.get_all("Report", filters={"module": module}, pluck="name")
        custom_fields = frappe.get_all("Custom Field", filters={"module": module}, fields=["dt", "fieldname", "fieldtype", "label"])
        pages = frappe.get_all("Page", filters={"module": module}, pluck="name")
        
        # Sometimes custom fields are not strictly tied to the module string if created manually, 
        # let's also check fields starting with 'custom_' in standard doctypes that are exported in red_app
        import os
        red_app_path = frappe.get_app_path('red_app')
        custom_folder = os.path.join(red_app_path, 'custom')
        exported_custom_fields = []
        if os.path.exists(custom_folder):
            import glob
            for f in glob.glob(os.path.join(custom_folder, '**/*.json'), recursive=True):
                exported_custom_fields.append(os.path.basename(f))
                
        out = {
            "doctypes": doctypes + custom_doctypes,
            "reports": reports,
            "custom_fields": custom_fields,
            "pages": pages,
            "exported_json_files": exported_custom_fields
        }
        
        print("===DATA_START===")
        print(json.dumps(out))
        print("===DATA_END===")

    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
