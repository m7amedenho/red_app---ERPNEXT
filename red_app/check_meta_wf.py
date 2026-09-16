def run():
    
    import frappe
    with open('/home/redtch/redtch/apps/frappe/frappe/model/meta.py', 'r', encoding='utf-8') as f:
        code = f.read()
        import re
        match = re.search(r'def get_workflow\(.*?:(.*?)(?=def |$)', code, re.DOTALL)
        if match:
            print("get_workflow:", match.group(1))
        else:
            print("get_workflow NOT found")
    