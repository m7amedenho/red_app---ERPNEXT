def run():
    
    import frappe
    
    def add_bypass_transition(workflow_name):
        doc = frappe.get_doc('Workflow', workflow_name)
        
        # Check if transition already exists
        exists = False
        for t in doc.transitions:
            if t.state == 'مسودة' and t.next_state == 'معتمد نهائيا' and t.allowed == 'Tower Office User':
                exists = True
                break
                
        if not exists:
            doc.append('transitions', {
                'state': 'مسودة',
                'action': 'اعتماد فوري (البرج)',
                'next_state': 'معتمد نهائيا',
                'allowed': 'Tower Office User'
            })
            doc.save(ignore_permissions=True)
            print(f"Added bypass transition to {workflow_name}")
        else:
            print(f"Bypass transition already exists in {workflow_name}")
    
    add_bypass_transition('موافقات العملاء')
    add_bypass_transition('موافقات الفواتير الفورية')
    frappe.db.commit()
    