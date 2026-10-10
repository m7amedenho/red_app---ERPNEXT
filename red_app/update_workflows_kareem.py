
import frappe

def execute():
    try:
        user_email = "k.elhelaly@redtch.com"
        workflows_to_update = ["موافقات طلبات المواد", "موافقات العملاء"]
        
        for wf_name in workflows_to_update:
            if frappe.db.exists("Workflow", wf_name):
                doc = frappe.get_doc("Workflow", wf_name)
                modified = False
                
                # Check draft transitions
                has_draft_kareem = any(t.state == "مسودة" and t.next_state == "في انتظار الحسابات" for t in doc.transitions)
                
                if not has_draft_kareem:
                    # Modify existing
                    for t in doc.transitions:
                        if t.state == "مسودة" and t.next_state == "في انتظار مدير المنطقة":
                            t.condition = f'doc.owner != "{user_email}"'
                            modified = True
                        if t.state == "مطلوب تعديل" and t.next_state == "في انتظار مدير المنطقة":
                            t.condition = f'doc.owner != "{user_email}"'
                            modified = True
                            
                    # Add new
                    doc.append("transitions", {
                        "state": "مسودة",
                        "action": "إرسال للحسابات",
                        "next_state": "في انتظار الحسابات",
                        "condition": f'doc.owner == "{user_email}"',
                        "allowed": "WF - Sales Rep"
                    })
                    
                    doc.append("transitions", {
                        "state": "مطلوب تعديل",
                        "action": "إعادة إرسال للحسابات",
                        "next_state": "في انتظار الحسابات",
                        "condition": f'doc.owner == "{user_email}"',
                        "allowed": "WF - Sales Rep"
                    })
                    
                if modified or not has_draft_kareem:
                    # We might need to ensure the "إرسال للحسابات" action is allowed by someone, normally WF - Sales Rep
                    # I'll just find what role was allowed for the original action and copy it.
                    # But the easiest is to just rely on the append above with "WF - Sales Rep".
                    # Let's fix up the "allowed" roles to match the original ones exactly
                    original_allowed = "WF - Sales Rep"
                    for t in doc.transitions:
                        if t.state == "مسودة" and t.next_state == "في انتظار مدير المنطقة":
                            original_allowed = t.allowed
                            
                    for t in doc.transitions:
                        if t.action in ["إرسال للحسابات", "إعادة إرسال للحسابات"]:
                            t.allowed = original_allowed

                    doc.save(ignore_permissions=True)
                    print(f"Updated {wf_name}")
                else:
                    print(f"{wf_name} already has the conditions.")
                    
        # Export fixtures for Workflow
        frappe.enqueue("frappe.utils.fixtures.export_fixtures", queue="short")
        print("===SUCCESS_WORKFLOWS_UPDATED_AND_FIXTURES_EXPORTED===")
        
    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
