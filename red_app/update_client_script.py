
import frappe

def run():
    doc = frappe.get_doc("Client Script", "Sales Order Credit and Stock Check")
    old_script = doc.script
    
    # We will remove the stock validation part
    import re
    # The stock validation part starts around `let stock_errors = [];`
    # and ends at `is_valid = false; \n }` before the final `if (!is_valid)`
    
    # Let's find the start of stock validation
    stock_start = old_script.find("let stock_errors = [];")
    if stock_start == -1:
        print("Could not find stock_errors array initialization.")
        return
        
    # Let's find the end of the stock validation block
    # It ends right before: `if (!is_valid) {`
    stock_end = old_script.find("if (!is_valid) {", stock_start)
    if stock_end == -1:
        print("Could not find end of stock validation block.")
        return
        
    new_script = old_script[:stock_start] + old_script[stock_end:]
    
    doc.script = new_script
    doc.save(ignore_permissions=True)
    frappe.db.commit()
    print("Script updated successfully. Stock validation removed.")
