def run():
    
    import frappe
    wfs = frappe.get_all('Workflow', filters={'document_type': 'Sales Order', 'is_active': 1}, fields=['name'])
    for w in wfs:
        transitions = frappe.get_all('Workflow Transition', filters={'parent': w.name}, fields=['state', 'action', 'next_state'])
        print("WF:", w.name)
        for t in transitions:
            print(t)
    