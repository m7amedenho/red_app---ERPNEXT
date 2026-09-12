import frappe
import firebase_admin
from firebase_admin import credentials, messaging
import os

def init_firebase():
    if not firebase_admin._apps:
        site_config = frappe.get_site_config()
        cert_path = site_config.get("firebase_service_account_path")
        
        if not cert_path or not os.path.exists(cert_path):
            frappe.log_error("Firebase Admin SDK JSON path not found in site_config", "FCM Error")
            return False
            
        cred = credentials.Certificate(cert_path)
        firebase_admin.initialize_app(cred)
    return True

@frappe.whitelist(allow_guest=False)
def send_notification(user, title, body, doctype=None, docname=None):
    if not init_firebase():
        return
    
    # نجيب الـ Token بتاع اليوزر
    fcm_token = frappe.db.get_value("User", user, "custom_fcm_token")
    if not fcm_token:
        return
    
    try:
        data_payload = {}
        if doctype and docname:
            data_payload = {"doctype": doctype, "name": docname}

        message = messaging.Message(
            notification=messaging.Notification(title=title, body=body),
            data=data_payload,
            token=fcm_token,
        )
        response = messaging.send(message)
        
        # نعمل Notification Log جوه النظام عشان تظهر كمان في الـ Web
        frappe.get_doc({
            "doctype": "Notification Log",
            "subject": title,
            "document_type": doctype,
            "document_name": docname,
            "for_user": user
        }).insert(ignore_permissions=True)
        
        return response
    except Exception as e:
        frappe.log_error(f"FCM Send Error: {str(e)}", "FCM Error")
