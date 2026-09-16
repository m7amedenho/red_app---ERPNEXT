def run():
    
    import frappe
    wfs = frappe.get_all('Workflow', filters={'document_type': ['in', ['Sales Invoice', 'Customer']], 'is_active': 1}, fields=['name', 'document_type'])
    for w in wfs:
        print("Workflow:", w.name, "for", w.document_type)
        transitions = frappe.get_all('Workflow Transition', filters={'parent': w.name}, fields=['state', 'action', 'next_state', 'allowed'])
        for t in transitions:
            print("  ", t)
    