
import frappe

def run():
    doc = frappe.get_doc("Server Script", "الأتمتة الشاملة لطلبات المبيعات")
    script = doc.script
    
    # 1. Fix the warehouse name
    new_script = script.replace('"مخازن البذور - ALEX"', '"مخازن البذور - ANAHDA"')
    
    # 2. Remove the emoji from the button
    new_script = new_script.replace('📱 عرض وتحديث في النظام', 'عرض وتحديث في النظام')
    new_script = new_script.replace('📱 عرض المستند', 'عرض المستند')
    
    if new_script != script:
        doc.script = new_script
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        print("Script updated: Fixed warehouse name and removed emoji.")
    else:
        print("No changes were needed or found.")
