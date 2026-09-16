import frappe, json

def run():
    res = {}
    for r in ["كشف حساب المندوب", "دفتر الأستاذ التفصيلي"]:
        try:
            doc = frappe.get_doc("Report", r)
            res[r] = {
                "report_type": doc.report_type,
                "query": doc.query or doc.report_script,
            }
        except Exception as e:
            res[r] = str(e)
            
    print(json.dumps(res, ensure_ascii=False, indent=2))
