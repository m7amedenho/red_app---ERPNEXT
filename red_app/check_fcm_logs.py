
import frappe
import json

def execute():
    try:
        errors = frappe.get_all("Error Log", filters={"method": ["like", "%FCM%"]}, fields=["name", "method", "error"], limit=5, order_by="creation desc")
        
        # also get the custom_fcm_token for a test user or just see if any exist
        tokens = frappe.get_all("User", filters={"custom_fcm_token": ["is", "set"]}, fields=["name", "custom_fcm_token"], limit=5)
        
        # check site config
        site_config = frappe.get_site_config()
        has_firebase = "firebase_service_account_path" in site_config
        
        out = {
            "fcm_errors": errors,
            "has_tokens": len(tokens) > 0,
            "sample_tokens": tokens,
            "has_firebase_config": has_firebase
        }
        
        with open("/home/redtch/redtch/fcm_status.json", "w", encoding="utf-8") as f:
            f.write(json.dumps(out, indent=4))

    except Exception as e:
        import traceback
        with open("/home/redtch/redtch/fcm_status_err.txt", "w", encoding="utf-8") as f:
            f.write(traceback.format_exc())
