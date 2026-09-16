def run():
    
    import frappe
    wps = frappe.get_all("Workspace", fields=["name", "label", "title"])
    for wp in wps:
        print(wp.name, "|", wp.label, "|", wp.title)
    