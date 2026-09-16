def run():
    
    import frappe
    
    fields = [f.fieldname for f in frappe.get_meta("Report").fields]
    if "javascript" in fields:
        doc = frappe.get_doc("Report", "قائمة أسعار الأصناف")
        doc.javascript = '''
    frappe.query_reports["قائمة أسعار الأصناف"] = {
        "filters": [
            {
                "fieldname":"item_group",
                "label": __("مجموعة الصنف"),
                "fieldtype": "Link",
                "options": "Item Group",
                "width": "80"
            },
            {
                "fieldname":"price_list",
                "label": __("قائمة الأسعار"),
                "fieldtype": "Link",
                "options": "Price List",
                "width": "80"
            },
            {
                "fieldname":"item_code",
                "label": __("الصنف"),
                "fieldtype": "Link",
                "options": "Item",
                "width": "80"
            }
        ]
    };
    '''
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        print("Javascript filters added successfully.")
    else:
        print("Javascript field not found in Report doctype!")
    