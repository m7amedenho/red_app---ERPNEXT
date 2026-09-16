def run():
    
    import frappe
    try:
        doc = frappe.get_doc("Workspace", "CRM")
        for link in doc.links:
            print(f"- {link.label}: {link.link_type} {link.link_to}")
    except Exception as e:
        print(e)
    