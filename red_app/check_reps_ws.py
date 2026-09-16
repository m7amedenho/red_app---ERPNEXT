def run():
    
    import frappe
    
    try:
        doc = frappe.get_doc("Workspace", "المندوبين")
        print("المندوبين workspace links:")
        for link in doc.links:
            print(f"- {link.label}: {link.link_type} {link.link_to}")
    except Exception as e:
        print("Error:", e)
    