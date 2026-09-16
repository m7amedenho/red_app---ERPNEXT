def run():
    
    import frappe
    formats = frappe.get_all("Print Format", filters={"doc_type": "Sales Invoice"}, fields=["name", "standard", "custom_format"])
    for f in formats:
        print(f.name, "| Standard:", f.standard, "| Custom:", "Yes" if f.custom_format else "No")
    