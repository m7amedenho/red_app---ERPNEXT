def run():
    
    import frappe
    import json
    
    scripts = frappe.get_all("Client Script", filters={"dt": ["in", ["Sales Invoice", "Sales Order"]]}, fields=["name", "dt", "script"])
    
    with open('/home/redtch/redtch/apps/red_app/red_app/cs_dump.json', 'w', encoding='utf-8') as f:
        json.dump(scripts, f, ensure_ascii=False, indent=2)
    
    print("Dumped all scripts to cs_dump.json")
    