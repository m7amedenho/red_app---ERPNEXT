
import frappe
import json

def run():
    warehouses = frappe.get_all("Warehouse", fields=["name"])
    print(json.dumps([w.name for w in warehouses]))
