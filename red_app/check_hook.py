def run():
    
    import frappe
    with open('/home/redtch/redtch/apps/frappe/frappe/model/workflow.py', 'r', encoding='utf-8') as f:
        code = f.read()
        if 'override_has_workflow' in code:
            print("override_has_workflow exists in workflow.py")
        else:
            print("override_has_workflow NOT found")
    