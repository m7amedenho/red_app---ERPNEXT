def run():
    
    import frappe
    import json
    doc = frappe.get_doc('Server Script', 'الأتمتة الشاملة لطلبات المبيعات')
    with open('/home/redtch/redtch/ss.json', 'w', encoding='utf-8') as f:
        f.write(json.dumps({'script': doc.script}, ensure_ascii=False))
    