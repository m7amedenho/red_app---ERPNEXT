def run():
    
    import frappe
    import json
    doc = frappe.get_doc('Server Script', 'الأتمتة الشاملة لطلبات المبيعات')
    print(json.dumps({'script': doc.script}))
    