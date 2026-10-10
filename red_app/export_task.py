
import frappe
import json

def execute():
    try:
        data = {
            "Cost Center": [],
            "Warehouse": [],
            "Item": [],
            "Customer": []
        }
        
        # 1. Cost Centers
        # We should get them ordered by lft to maintain tree structure
        ccs = frappe.get_all("Cost Center", fields=["*"], order_by="lft asc")
        for cc in ccs:
            if cc.name != "المركز الرئيسي - ASC": # skip root if it already exists in target
                data["Cost Center"].append(cc)
                
        # 2. Warehouses
        whs = frappe.get_all("Warehouse", fields=["*"], order_by="lft asc")
        for wh in whs:
            data["Warehouse"].append(wh)
            
        # 3. Items
        items = frappe.get_all("Item", fields=["*"])
        for it in items:
            doc = frappe.get_doc("Item", it.name)
            data["Item"].append(doc.as_dict())
            
        # 4. Customers
        customers = frappe.get_all("Customer", fields=["*"])
        for c in customers:
            doc = frappe.get_doc("Customer", c.name)
            data["Customer"].append(doc.as_dict())

        with open("/tmp/master_data.json", "w") as f:
            json.dump(data, f, default=str)
            
        print("===EXPORT_SUCCESS===")
        
    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
