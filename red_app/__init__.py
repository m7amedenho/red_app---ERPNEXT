__version__ = "0.0.1"


import frappe
from frappe.model.meta import Meta

# Store original get_workflow method
original_meta_get_workflow = Meta.get_workflow

def custom_meta_get_workflow(self):
    # Workflow actions are only for users who can actually participate in an
    # approval step. Office users otherwise get blocked on draft documents:
    # the workflow replaces normal Save/Submit controls but offers them no
    # permitted transition.
    workflow_doctypes = {
        "Customer",
        "Sales Invoice",
        "Sales Order",
        "Material Request",
    }
    if self.name in workflow_doctypes:
        if frappe.session and frappe.session.user:
            try:
                roles = frappe.get_roles(frappe.session.user)
                workflow_roles = {
                    "WF - Sales Rep",
                    "Field Sales Rep",
                    "WF - Region Manager",
                    "WF - Accounts Manager",
                    "WF - General Manager",
                }
                if not workflow_roles.intersection(roles):
                    return None
            except Exception:
                pass
    
    # Otherwise return standard workflow logic
    return original_meta_get_workflow(self)

# Apply monkey patch
Meta.get_workflow = custom_meta_get_workflow
