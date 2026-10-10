
import frappe
import json

def ensure_link(doctype, name):
    if not name: return
    if not frappe.db.exists(doctype, name):
        try:
            doc = frappe.new_doc(doctype)
            if doctype == 'Item Group':
                doc.item_group_name = name
                doc.parent_item_group = 'All Item Groups'
                doc.is_group = 0
            elif doctype == 'Customer Group':
                doc.customer_group_name = name
            elif doctype == 'Territory':
                doc.territory_name = name
                doc.parent_territory = 'All Territories'
                doc.is_group = 0
            elif doctype == 'UOM':
                doc.uom_name = name
            elif doctype == 'Brand':
                doc.brand = name
            elif doctype == 'Company':
                return # Can't auto-create easily, should exist
            else:
                doc.update({"name": name})
                # Guess primary field
                for df in doc.meta.fields:
                    if df.reqd and df.fieldtype == 'Data':
                        doc.set(df.fieldname, name)
            
            doc.insert(ignore_permissions=True, ignore_mandatory=True)
            frappe.db.commit()
        except Exception as e:
            print(f"Could not create missing link {doctype} {name}: {e}")

def execute():
    try:
        with open("/tmp/master_data.json", "r") as f:
            data = json.load(f)
            
        print("Starting Import...")
        
        # 1. Cost Centers
        for cc in data.get("Cost Center", []):
            if not frappe.db.exists("Cost Center", cc["name"]):
                ensure_link("Company", cc.get("company"))
                ensure_link("Cost Center", cc.get("parent_cost_center"))
                try:
                    doc = frappe.get_doc(cc)
                    doc.insert(ignore_permissions=True)
                except Exception as e:
                    print(f"Error CC {cc['name']}: {e}")
                    
        # 2. Warehouses
        for wh in data.get("Warehouse", []):
            if not frappe.db.exists("Warehouse", wh["name"]):
                ensure_link("Company", wh.get("company"))
                if wh.get("parent_warehouse"):
                    ensure_link("Warehouse", wh.get("parent_warehouse"))
                try:
                    doc = frappe.get_doc(wh)
                    doc.insert(ignore_permissions=True)
                except Exception as e:
                    print(f"Error WH {wh['name']}: {e}")
                    
        # 3. Items
        for it in data.get("Item", []):
            if not frappe.db.exists("Item", it["name"]):
                ensure_link("Item Group", it.get("item_group"))
                ensure_link("UOM", it.get("stock_uom"))
                ensure_link("Brand", it.get("brand"))
                try:
                    doc = frappe.get_doc(it)
                    # Remove some fields that might cause issues
                    for field in ["creation", "modified", "owner", "modified_by", "_user_tags", "_comments", "_assign", "_liked_by"]:
                        doc.pop(field, None)
                    doc.insert(ignore_permissions=True)
                except Exception as e:
                    print(f"Error Item {it['name']}: {e}")

        # 4. Customers
        for cu in data.get("Customer", []):
            if not frappe.db.exists("Customer", cu["name"]):
                ensure_link("Customer Group", cu.get("customer_group"))
                ensure_link("Territory", cu.get("territory"))
                try:
                    doc = frappe.get_doc(cu)
                    for field in ["creation", "modified", "owner", "modified_by", "_user_tags", "_comments", "_assign", "_liked_by"]:
                        doc.pop(field, None)
                    doc.insert(ignore_permissions=True)
                except Exception as e:
                    print(f"Error Customer {cu['name']}: {e}")

        frappe.db.commit()
        print("===IMPORT_SUCCESS===")
        
    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
