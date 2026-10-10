
import frappe
import re

def run():
    doc = frappe.get_doc("Server Script", "الأتمتة الشاملة لطلبات المبيعات")
    script = doc.script
    
    # We want to replace the part that generates multiple buttons with a single smart button.
    # We will search for action_buttons_html generation blocks and replace them.
    
    # Block 1 (with target_role)
    pattern1 = r'action_buttons_html = f\"\"\"\s*<div style="margin-top: 30px; text-align: center; background: #f8f9fa;.*?<p style="margin-top: 0;.*?</p>.*?<a href="\{approve_url\}".*?</a>.*?<a href="\{modify_url\}".*?</a>.*?\{reject_btn\}.*?</div>\s*\"\"\"'
    
    # Block 2 (with target_role exception)
    pattern2 = r'action_buttons_html = f\"\"\"\s*<div style="margin-top: 30px; text-align: center; background: #f8f9fa;.*?<p style="margin-top: 0;.*?</p>.*?<a href="\{doc_url\}".*?</a>.*?<a href="\{doc_url\}".*?</a>.*?<a href="\{doc_url\}".*?</a>.*?</div>\s*\"\"\"'
    
    # Replacement string
    replacement = '''action_buttons_html = f"""
                    <div style="margin-top: 30px; text-align: center;">
                        <a href="https://nahda.alexasfor.com/api/method/red_app.api.open_doc?doctype=Sales%20Order&name={doc.name}" style="background: #007bff; color: white; padding: 12px 30px; text-decoration: none; border-radius: 4px; font-weight: bold; font-size: 16px; display: inline-block; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">📱 عرض وتحديث في النظام</a>
                    </div>
                    """'''
                    
    new_script = re.sub(pattern1, replacement, script, flags=re.DOTALL)
    new_script = re.sub(pattern2, replacement, new_script, flags=re.DOTALL)
    
    # Block 3 (without target_role - maybe replace it too just in case)
    pattern3 = r'action_buttons_html = f\"\"\"\s*<div style="text-align: center; margin-top: 30px;">.*?<a href="\{doc_url\}".*?</a>.*?</div>\s*\"\"\"'
    replacement3 = '''action_buttons_html = f"""
                <div style="text-align: center; margin-top: 30px;">
                    <a href="https://nahda.alexasfor.com/api/method/red_app.api.open_doc?doctype=Sales%20Order&name={doc.name}" style="background: {header_color}; color: white; padding: 12px 30px; text-decoration: none; border-radius: 4px; font-weight: bold; font-size: 16px; display: inline-block; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">📱 عرض المستند</a>
                </div>
                """'''
    new_script = re.sub(pattern3, replacement3, new_script, flags=re.DOTALL)

    
    if new_script != script:
        doc.script = new_script
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        print("Script updated with the new smart button.")
    else:
        print("Script was not changed. Regex might have failed or it's already updated.")
