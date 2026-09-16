def run():
    
    import frappe
    import frappe.model.workflow
    
    # Mock user for testing
    frappe.session.user = "Administrator"
    
    original_get_workflow_name = frappe.model.workflow.get_workflow_name
    
    def custom_get_workflow_name(doctype):
        if doctype in ["Sales Invoice", "Customer"]:
            if "Tower Office User" in frappe.get_roles(frappe.session.user):
                return None
        return original_get_workflow_name(doctype)
    
    frappe.model.workflow.get_workflow_name = custom_get_workflow_name
    
    # Let's test
    frappe.session.user = "test@redtch.com" # Assume this user doesn't exist or has Tower Office User? Let's just create a mock user
    print("For Admin:", frappe.model.workflow.get_workflow_name("Sales Invoice"))
    
    user = frappe.get_doc({
        "doctype": "User",
        "email": "tower@redtch.com",
        "first_name": "Tower",
        "roles": [{"role": "Tower Office User"}]
    })
    try: user.insert(ignore_permissions=True)
    except: pass
    
    frappe.session.user = "tower@redtch.com"
    print("For Tower User:", frappe.model.workflow.get_workflow_name("Sales Invoice"))
    