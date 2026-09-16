def run():
    
    import frappe
    with open('/home/redtch/redtch/apps/frappe/frappe/model/document.py', 'r', encoding='utf-8') as f:
        for line in f:
            if 'workflow' in line.lower() or 'Workflow' in line:
                print(line.strip())
    