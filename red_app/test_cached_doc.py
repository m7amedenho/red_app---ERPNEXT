def run():
    
    import frappe
    try:
        doc = frappe.get_cached_doc("Workflow", None)
        print("Success:", doc)
    except Exception as e:
        print("Error:", e)
    