def run():
    
    import frappe
    import json
    import os
    
    scripts = frappe.get_all("Client Script", filters={"dt": ["in", ["Sales Invoice", "Sales Order"]]}, fields=["name", "dt", "script"])
    
    os.makedirs('/home/redtch/redtch/apps/red_app/red_app/scripts_dump', exist_ok=True)
    for s in scripts:
        safe_name = s.name.replace(" ", "_").replace("/", "_")
        with open(f'/home/redtch/redtch/apps/red_app/red_app/scripts_dump/{safe_name}.js', 'w', encoding='utf-8') as f:
            f.write(s.script)
    
    print("Dumped all scripts to scripts_dump directory.")
    