
import frappe
import json

def execute():
    try:
        ws_name = "إدارة المناديب"
        
        if frappe.db.exists("Workspace", ws_name):
            doc = frappe.get_doc("Workspace", ws_name)
            doc.links = []
            doc.shortcuts = []
        else:
            doc = frappe.new_doc("Workspace")
            doc.name = ws_name
            
        doc.title = ws_name
        doc.label = ws_name
        doc.module = "Red App"
        doc.is_standard = 0
        doc.public = 1
        doc.icon = "users"
        
        # Add Shortcuts
        doc.append("shortcuts", {
            "type": "DocType",
            "link_to": "Quotation",
            "label": "عروض الأسعار",
            "format": "Standard",
            "color": "Grey"
        })
        
        doc.append("shortcuts", {
            "type": "DocType",
            "link_to": "Sales Person",
            "label": "تسجيل مندوب",
            "format": "Standard",
            "color": "Grey"
        })
        
        # Add Links (Card and Reports)
        doc.append("links", {
            "type": "Card Break",
            "label": "التقارير",
            "hidden": 0
        })
        
        reports = [
            "تقرير مصروفات السيارات",
            "تقرير مصروفات المندوبين",
            "تقرير عمولة المناديب على المبيعات النقدية",
            "تقرير أداء المناديب",
            "مديونية مندوب",
            "ربحية مندوب"
        ]
        
        for r in reports:
            doc.append("links", {
                "type": "Link",
                "link_type": "Report",
                "link_to": r,
                "label": r,
                "is_query_report": 1
            })
            
        # JSON content
        content = [
            {"id":"header_q","type":"header","data":{"text":"<span class=\"h4\"><b>الوصول السريع</b></span>","col":12}},
            {"id":"short_q1","type":"shortcut","data":{"shortcut_name":"عروض الأسعار","col":4}},
            {"id":"short_q2","type":"shortcut","data":{"shortcut_name":"تسجيل مندوب","col":4}},
            {"id":"header_r","type":"header","data":{"text":"<span class=\"h4\"><b>تقارير المندوبين</b></span>","col":12}},
            {"id":"card_r","type":"card","data":{"card_name":"التقارير","col":4}}
        ]
        doc.content = json.dumps(content)
        
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        
        print("===WORKSPACE_CREATED===")
        
    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
