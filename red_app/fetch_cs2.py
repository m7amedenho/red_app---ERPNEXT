
import frappe

scripts = frappe.get_all("Client Script", filters={"dt": ["in", ["Sales Invoice", "Sales Order"]]}, fields=["name", "dt", "script"])

for s in scripts:
    if "refresh" in s.script or "set_value" in s.script:
        print("=======", s.dt, "-", s.name, "=======")
        print(s.script)
