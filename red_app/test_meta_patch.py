def run():
    
    import frappe
    from frappe.model.meta import Meta
    
    # Setup mock user
    user = frappe.get_doc({
        "doctype": "User",
        "email": "tower2@redtch.com",
        "first_name": "Tower2",
        "roles": [{"role": "Tower Office User"}]
    })
    try: user.insert(ignore_permissions=True)
    except: pass
    
    frappe.session.user = "tower2@redtch.com"
    
    # Setup monkey patch
    original_get_workflow = Meta.get_workflow
    
    def custom_get_workflow(self):
        if self.name in ["Sales Invoice", "Customer"]:
            if frappe.session and frappe.session.user:
                if "Tower Office User" in frappe.get_roles(frappe.session.user):
                    return None
        return original_get_workflow(self)
    
    Meta.get_workflow = custom_get_workflow
    
    # Test creating a Customer
    try:
        c = frappe.new_doc("Customer")
        c.customer_name = "Test Tower Customer Bypass"
        c.customer_group = "All Customer Groups"
        c.territory = "All Territories"
        c.customer_type = "Company"
        c.insert(ignore_permissions=True)
        print("Customer created successfully without workflow state:", getattr(c, "workflow_state", None))
        frappe.db.rollback()
    except Exception as e:
        print("Error:", e)
    