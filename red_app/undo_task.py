
import frappe
import json

def execute():
    try:
        with open("/tmp/master_data.json", "r") as f:
            data = json.load(f)
            
        print("Starting Undo Import...")
        
        # We delete in reverse order of dependencies:
        # Customers, Items, Warehouses, Cost Centers
        
        # 4. Customers
        deleted_customers = 0
        for cu in data.get("Customer", []):
            if frappe.db.exists("Customer", cu["name"]):
                try:
                    frappe.delete_doc("Customer", cu["name"], force=1, ignore_permissions=True)
                    deleted_customers += 1
                except Exception as e:
                    print(f"Error deleting Customer {cu['name']}: {e}")

        # 3. Items
        deleted_items = 0
        for it in data.get("Item", []):
            if frappe.db.exists("Item", it["name"]):
                try:
                    frappe.delete_doc("Item", it["name"], force=1, ignore_permissions=True)
                    deleted_items += 1
                except Exception as e:
                    print(f"Error deleting Item {it['name']}: {e}")

        # 2. Warehouses
        deleted_warehouses = 0
        # Delete children first (reverse order)
        whs = list(reversed(data.get("Warehouse", [])))
        for wh in whs:
            if frappe.db.exists("Warehouse", wh["name"]):
                try:
                    frappe.delete_doc("Warehouse", wh["name"], force=1, ignore_permissions=True)
                    deleted_warehouses += 1
                except Exception as e:
                    print(f"Error deleting WH {wh['name']}: {e}")
                    
        # 1. Cost Centers
        deleted_ccs = 0
        ccs = list(reversed(data.get("Cost Center", [])))
        for cc in ccs:
            if frappe.db.exists("Cost Center", cc["name"]):
                try:
                    frappe.delete_doc("Cost Center", cc["name"], force=1, ignore_permissions=True)
                    deleted_ccs += 1
                except Exception as e:
                    print(f"Error deleting CC {cc['name']}: {e}")

        frappe.db.commit()
        print(f"Undo completed: {deleted_customers} Customers, {deleted_items} Items, {deleted_warehouses} Warehouses, {deleted_ccs} Cost Centers.")
        
    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
