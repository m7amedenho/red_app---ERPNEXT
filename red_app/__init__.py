__version__ = "0.0.1"


import frappe
from frappe.model.meta import Meta

# Store original get_workflow method
original_meta_get_workflow = Meta.get_workflow

def custom_meta_get_workflow(self):
    # Only bypass for specific doctypes
    if self.name in ["Sales Invoice", "Customer"]:
        if frappe.session and frappe.session.user:
            # Check if user has Tower Office User role
            try:
                roles = frappe.get_roles(frappe.session.user)
                if "Tower Office User" in roles:
                    return None
            except Exception:
                pass
    
    # Otherwise return standard workflow logic
    return original_meta_get_workflow(self)

# Apply monkey patch
Meta.get_workflow = custom_meta_get_workflow
