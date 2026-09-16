def run():
    
    import frappe
    for name in ['Stock Entry Issue Notification', 'الاتمتة لطلب المواد', 'Notification Material Request']:
        try:
            doc = frappe.get_doc('Server Script', name)
            print("====== " + name + " ======")
            print(doc.script)
        except Exception as e:
            print("Error:", e)
    