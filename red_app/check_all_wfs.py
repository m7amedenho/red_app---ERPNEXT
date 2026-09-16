def run():
    
    import frappe
    
    def print_wf(name):
        try:
            wf = frappe.get_doc("Workflow", name)
            print(f"Workflow: {name}")
            for t in wf.transitions:
                print(f"  {t.state} --({t.action})[{t.allowed}]--> {t.next_state}")
            print()
        except Exception as e:
            pass
    
    for wf in frappe.get_all("Workflow", pluck="name"):
        print_wf(wf)
    