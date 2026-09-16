def run():
    
    import frappe
    import json
    with open('/home/redtch/redtch/ss_update.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    s_doc = frappe.get_doc('Server Script', 'الأتمتة الشاملة لطلبات المبيعات')
    s_doc.script = data['script']
    s_doc.save()
    print("Updated successfully")
    