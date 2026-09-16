import frappe
from frappe.utils import strip_html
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
def send_notification(user, title, body, doctype=None, docname=None, create_notification_log=True):
    if not init_firebase():
        return
    
    # نجيب الـ Token بتاع اليوزر
    fcm_token = frappe.db.get_value("User", user, "custom_fcm_token")
    if not fcm_token:
        return
    
    try:
        data_payload = {}
        if doctype:
            data_payload["doctype"] = str(doctype)
        if docname:
            data_payload["name"] = str(docname)

        message = messaging.Message(
            notification=messaging.Notification(title=str(title), body=str(body)),
            data=data_payload,
            token=fcm_token,
        )
        response = messaging.send(message)
        
        if create_notification_log:
            # نعمل Notification Log جوه النظام عشان تظهر كمان في الـ Web لو مش موجودة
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

def on_notification_log_inserted(doc, method=None):
    """
    Triggers on after_insert of Notification Log.
    Sends FCM Push Notification to the recipient (doc.for_user),
    especially for mentions in comments and document assignments.
    """
    try:
        user = doc.for_user
        if not user or user in ("Guest", "Administrator"):
            return

        # لا نرسل إشعار للشخص نفسه لو هو اللي كاتب الكومنت
        if doc.from_user and doc.from_user == user:
            return

        # تنظيف العنوان والنص من أي وسوم HTML
        raw_title = doc.subject or doc.title or "إشعار جديد"
        clean_title = strip_html(raw_title).replace("\n", " ").strip()

        raw_body = doc.email_content or doc.description or ""
        clean_body = strip_html(raw_body).replace("\n", " ").strip()
        if not clean_body or clean_body == clean_title:
            clean_body = clean_title

        # لو الإشعار منشن (Mention)
        if doc.type == "Mention":
            sender_name = frappe.db.get_value("User", doc.from_user, "full_name") or doc.from_user
            doc_label = doc.document_type or "المستند"
            clean_title = f"أشار إليك {sender_name} في {doc_label}"

        send_notification(
            user=user,
            title=clean_title,
            body=clean_body,
            doctype=doc.document_type,
            docname=doc.document_name,
            create_notification_log=False
        )
    except Exception as e:
        frappe.log_error(f"Error in on_notification_log_inserted: {str(e)}", "FCM Mention Error")
