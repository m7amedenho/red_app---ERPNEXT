def run():
    
    import frappe
    import json
    
    workspaces = frappe.get_all("Workspace", fields=["name", "label"])
    print(json.dumps(workspaces, ensure_ascii=False, indent=2))
    