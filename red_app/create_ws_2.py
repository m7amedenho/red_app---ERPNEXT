def run():
    
    import frappe
    import json
    
    def setup_workspace():
        name = "المندوبين"
        if frappe.db.exists("Workspace", name):
            doc = frappe.get_doc("Workspace", name)
        else:
            doc = frappe.new_doc("Workspace")
            doc.name = name
            doc.label = name
            doc.title = name
            doc.is_standard = 0
            doc.public = 1
            doc.module = "Selling"
            doc.type = "Workspace"
            doc.icon = "users"
    
        doc.content = json.dumps([
            {"id":"head_1", "type":"header", "data":{"text": "العمليات", "col": 12}},
            {"id":"card_1", "type":"shortcut", "data":{"shortcut_name": "Treasury", "col": 4}},
            {"id":"card_2", "type":"shortcut", "data":{"shortcut_name": "Customer Visit", "col": 4}},
            {"id":"head_2", "type":"header", "data":{"text": "التقارير", "col": 12}}
        ])
        
        doc.links = []
        doc.append("links", {
            "label": "العمليات",
            "type": "Card Break",
        })
        doc.append("links", {
            "label": "الخزينة",
            "type": "Link",
            "link_type": "DocType",
            "link_to": "Treasury"
        })
        doc.append("links", {
            "label": "Customer Visit",
            "type": "Link",
            "link_type": "DocType",
            "link_to": "Customer Visit"
        })
        doc.append("links", {
            "label": "التقارير",
            "type": "Card Break",
        })
        doc.append("links", {
            "label": "مبيعات المناديب",
            "type": "Link",
            "link_type": "Report",
            "link_to": "Sales Person-wise Transaction Summary"
        })
        
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        print("Workspace created successfully.")
    
    setup_workspace()
    