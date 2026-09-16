
import frappe

def create_server_script():
    name = "التحقق من الرقم القومي للعميل"
    if frappe.db.exists("Server Script", name):
        doc = frappe.get_doc("Server Script", name)
    else:
        doc = frappe.new_doc("Server Script")
        doc.name = name
        doc.script_type = "DocType Event"
        doc.reference_doctype = "Customer"
        doc.doctype_event = "Before Save"
        doc.module = "red_app"
        
    doc.script = '''
if doc.custom_الرقم_القومى:
    existing_customer = frappe.db.get_value("Customer", {
        "custom_الرقم_القومى": doc.custom_الرقم_القومى,
        "name": ["!=", doc.name]
    }, "customer_name")
    
    if existing_customer:
        frappe.throw(f"عفواً، لا يمكن الحفظ. الرقم القومي ({doc.custom_الرقم_القومى}) مُسجل بالفعل مسبقاً باسم العميل: <b>{existing_customer}</b>")
'''
    doc.disabled = 0
    doc.save(ignore_permissions=True)
    frappe.db.commit()
    print("Server script created successfully.")

create_server_script()
