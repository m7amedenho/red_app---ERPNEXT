def run():
    
    import frappe
    import json
    
    try:
        doc = frappe.get_doc("Workspace", "Selling")
        print("Selling workspace links:")
        for link in doc.links:
            print(f"- {link.label}: {link.link_type} {link.link_to}")
    except Exception as e:
        print(e)
    