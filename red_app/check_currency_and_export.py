
import frappe
import json

def execute():
    try:
        # Check Currency Exchange Settings
        exchange_settings = None
        if frappe.db.exists("Currency Exchange Settings", "Currency Exchange Settings"):
            doc = frappe.get_doc("Currency Exchange Settings")
            exchange_settings = {
                "api_endpoint": doc.get("api_endpoint"),
                "req_params": doc.get("req_params")
            }
        
        # Check scheduled jobs for exchange rate
        jobs = frappe.get_all("Scheduled Job Type", filters={"method": ["like", "%exchange%"]}, fields=["name", "method", "frequency", "stopped"])
        
        # We also need to export fixtures
        frappe.enqueue("frappe.utils.fixtures.export_fixtures", queue="short")
        
        out = {
            "exchange_settings": exchange_settings,
            "jobs": jobs,
            "fixtures": "export_fixtures job queued successfully."
        }
        
        print("===DATA_START===")
        print(json.dumps(out))
        print("===DATA_END===")

    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
