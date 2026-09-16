
import frappe
import json

scripts = frappe.get_all("Client Script", filters={"dt": ["in", ["Sales Invoice", "Sales Order"]]}, fields=["name", "dt", "script"])

for s in scripts:
    print("="*40)
    print("DocType:", s.dt)
    print("Name:", s.name)
    print("Script:")
    print(s.script)
