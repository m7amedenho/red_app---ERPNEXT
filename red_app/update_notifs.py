
import frappe
import re

def run():
    doc = frappe.get_doc("Server Script", "Notification Sales Order")
    script = doc.script
    
    # We want to insert logic for doc.owner when state is waiting for accounts or GM.
    # Current script has:
    # 	elif new_state == "في انتظار الحسابات":
    # 		target_role = "WF - Accounts Manager"
    # 		subject = f"مراجعة حسابية: طلبية مبيعات {doc.name}"
    
    # Let's replace the loop at the bottom instead, or just do string replacement.
    
    # First change "تم الاعتماد النهائي" to "تم الموافقة عليها نهائيا"
    script = script.replace('subject = f"تم الاعتماد النهائي: طلبية مبيعات {doc.name}"', 'subject = f"تم الموافقة عليها نهائيا: {doc.name}"')
    
    # Now, add doc.owner to get "تم الموافقة عليها جزئيا" if target_role is Accounts or GM
    
    # Let's find the loop:
    # 	for user in set(recipients):
    # 		frappe.get_doc({
    
    owner_notification_code = '''
	# إشعار الموافقة الجزئية لمنشئ الطلب
	if new_state in ["في انتظار الحسابات", "في انتظار المدير العام"]:
		frappe.enqueue(
			"red_app.fcm.send_notification",
			user=doc.owner,
			title=f"تم الموافقة عليها جزئيا: {doc.name}",
			body=f"حالة الطلبية الآن: {new_state}",
			doctype=doc.doctype,
			docname=doc.name,
		)

	for user in set(recipients):'''
    
    if "إشعار الموافقة الجزئية لمنشئ الطلب" not in script:
        script = script.replace("	for user in set(recipients):", owner_notification_code)
        doc.script = script
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        print("Updated Server Script successfully.")
    else:
        print("Server Script already updated.")
