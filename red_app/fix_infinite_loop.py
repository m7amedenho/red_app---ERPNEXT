def run():
    
    import frappe
    
    def fix_script(name):
        doc = frappe.get_doc("Client Script", name)
        script_content = doc.script
        
        # Replace the problematic refresh block
        old_block = '''        if (frm.doc.customer && frm.doc.company && !frm.doc.custom_credit_limit && !frm.doc.custom_outstanding_amount) {
                frm.trigger('customer');
            }'''
        
        new_block = '''        // Prevent infinite loop if values are 0 by checking if they are completely undefined/null, or better yet, use a flag
            if (frm.doc.customer && frm.doc.company && frm.doc.custom_credit_limit === undefined && frm.doc.custom_outstanding_amount === undefined && !frm.__financial_fetched) {
                frm.__financial_fetched = true;
                frm.trigger('customer');
            }'''
            
        # Apply change
        if old_block in script_content:
            script_content = script_content.replace(old_block, new_block)
            
        # Also fix the customer trigger to set the flag just in case
        old_customer_trigger = '''    customer: function(frm) {'''
        new_customer_trigger = '''    customer: function(frm) {
            frm.__financial_fetched = true;'''
            
        if old_customer_trigger in script_content and new_customer_trigger not in script_content:
            script_content = script_content.replace(old_customer_trigger, new_customer_trigger)
    
        doc.script = script_content
        doc.save(ignore_permissions=True)
    
    fix_script("Sales Invoice - Credit and Stock Check")
    fix_script("Sales Order - Credit and Stock Check")
    frappe.db.commit()
    print("Scripts fixed successfully.")
    