def run():
    
    import frappe
    
    def add_gm_bypass(workflow_name, final_state):
        doc = frappe.get_doc("Workflow", workflow_name)
        exists = False
        for t in doc.transitions:
            if t.state == "مسودة" and t.next_state == final_state and t.allowed == "WF - General Manager":
                exists = True
                break
                
        if not exists:
            doc.append("transitions", {
                "state": "مسودة",
                "action": "اعتماد نهائي",
                "next_state": final_state,
                "allowed": "WF - General Manager"
            })
            doc.save(ignore_permissions=True)
            print(f"Added GM bypass to {workflow_name}")
        else:
            print(f"GM bypass already exists in {workflow_name}")
    
    # Add transitions
    add_gm_bypass('موافقات طلبات المواد', 'في انتظار أمين المخزن')
    add_gm_bypass('موافقات العملاء', 'معتمد نهائيا')
    add_gm_bypass('موافقات الفواتير الفورية', 'معتمد نهائيا')
    add_gm_bypass('موافقات المبيعات الفورية', 'معتمد نهائيا')
    
    frappe.db.commit()
    