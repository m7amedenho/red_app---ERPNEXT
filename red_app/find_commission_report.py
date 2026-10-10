
import frappe
import json

def execute():
    try:
        # Search for reports with commission or عمولة
        reports = frappe.get_all("Report", filters={"name": ["like", "%عمول%"]}, fields=["name", "report_type", "is_standard"])
        reports += frappe.get_all("Report", filters={"name": ["like", "%Commission%"]}, fields=["name", "report_type", "is_standard"])
        
        # Deduplicate
        seen = set()
        out = []
        for r in reports:
            if r.name not in seen:
                seen.add(r.name)
                # fetch the actual script/query if it's a script/query report
                doc = frappe.get_doc("Report", r.name)
                out.append({
                    "name": r.name,
                    "report_type": r.report_type,
                    "is_standard": r.is_standard,
                    "query": doc.query,
                    "script": doc.report_script
                })
                
        print("===DATA_START===")
        print(json.dumps(out))
        print("===DATA_END===")

    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
