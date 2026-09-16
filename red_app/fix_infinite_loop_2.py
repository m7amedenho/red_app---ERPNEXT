def run():
    
    import frappe
    
    def fix_all_scripts():
        scripts = frappe.get_all("Client Script", filters={"dt": ["in", ["Sales Invoice", "Sales Order"]]}, fields=["name"])
        for s in scripts:
            doc = frappe.get_doc("Client Script", s.name)
            script_content = doc.script
            
            old_block = '''        if (frm.doc.customer && frm.doc.company && !frm.doc.custom_credit_limit && !frm.doc.custom_outstanding_amount) {
                frm.trigger('customer');
            }'''
            
            new_block = '''        // Prevent infinite loop if values are 0 by using a flag
            if (frm.doc.customer && frm.doc.company && !frm.__financial_fetched) {
                frm.__financial_fetched = true;
                frm.trigger('customer');
            }'''
                
            old_customer_trigger = '''    customer: function(frm) {'''
            new_customer_trigger = '''    customer: function(frm) {
            frm.__financial_fetched = true;'''
            
            changed = False
            if old_block in script_content:
                script_content = script_content.replace(old_block, new_block)
                changed = True
                
            if old_customer_trigger in script_content and new_customer_trigger not in script_content:
                script_content = script_content.replace(old_customer_trigger, new_customer_trigger)
                changed = True
    
            if changed:
                doc.script = script_content
                doc.save(ignore_permissions=True)
                print("Fixed script:", s.name)
    
    fix_all_scripts()
    frappe.db.commit()
    print("Scripts fixed successfully.")
    