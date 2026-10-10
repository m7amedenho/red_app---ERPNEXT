
import frappe
import json

def execute():
    try:
        workflows = frappe.get_all("Workflow", filters={"is_active": 1}, fields=["name", "document_type"])
        out = []
        for wf in workflows:
            doc = frappe.get_doc("Workflow", wf.name)
            transitions = []
            for t in doc.transitions:
                transitions.append({
                    "state": t.state,
                    "action": t.action,
                    "next_state": t.next_state,
                    "condition": t.condition
                })
            out.append({
                "workflow": wf.name,
                "doctype": wf.document_type,
                "transitions": transitions
            })
            
        print("===DATA_START===")
        print(json.dumps(out))
        print("===DATA_END===")

    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
