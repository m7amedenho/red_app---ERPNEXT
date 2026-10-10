
import frappe
import json

def execute():
    try:
        ws_name = "إدارة المناديب"
        
        # Check if Workspace Sidebar exists
        if frappe.db.exists("Workspace Sidebar", ws_name):
            doc = frappe.get_doc("Workspace Sidebar", ws_name)
            doc.items = []
        else:
            doc = frappe.new_doc("Workspace Sidebar")
            doc.name = ws_name
            doc.title = ws_name
            
        doc.header_icon = "users"
        doc.module = "Red App"
        doc.app = "red_app"
        doc.standard = 1
        
        # Fast Access
        doc.append("items", {
            "label": "الوصول السريع",
            "type": "Section Break",
            "icon": "zap",
            "child": 0,
            "indent": 1
        })
        
        doc.append("items", {
            "label": "عروض الأسعار",
            "type": "Link",
            "link_type": "DocType",
            "link_to": "Quotation",
            "child": 1,
            "indent": 0
        })
        
        doc.append("items", {
            "label": "تسجيل مندوب",
            "type": "Link",
            "link_type": "DocType",
            "link_to": "Sales Person",
            "child": 1,
            "indent": 0
        })
        
        # Reports Section
        doc.append("items", {
            "label": "التقارير",
            "type": "Section Break",
            "icon": "sheet",
            "child": 0,
            "indent": 1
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
            doc.append("items", {
                "label": r,
                "type": "Link",
                "link_type": "Report",
                "link_to": r,
                "child": 1,
                "indent": 0
            })
            
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        
        print("===SIDEBAR_CREATED===")
        
    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
