
import frappe

def run():
    script_name = "Stock Entry Issue Notification"
    script_content = """
if doc.purpose == 'Material Transfer' and doc.custom_sales_rep:
    users_to_notify = set()
    
    # The custom_sales_rep field usually contains the name of the Sales Person.
    # We need to find the related User email for this Sales Person.
    # But if custom_sales_rep IS the email or user ID, we use it directly.
    # Let's check Employee or User.
    user_email = frappe.db.get_value("Sales Person", doc.custom_sales_rep, "user_id") or doc.custom_sales_rep
    if frappe.db.exists("User", user_email):
        users_to_notify.add(user_email)
    
    territories = frappe.get_all("Territory", filters={"custom_sales_person": doc.custom_sales_rep}, fields=["name", "territory_manager"])
    for t in territories:
        if t.territory_manager: users_to_notify.add(t.territory_manager)
        
    subject = f"بضاعة في الطريق: تم صرف الشحنة {doc.name}"
    
    items_html = "<table border='1' style='border-collapse: collapse; width: 100%; border-color: #ddd;' cellpadding='8'>\n"
    items_html += "<tr style='background-color: #f8f9fa;'><th>الصنف</th><th>الكمية</th><th>رقم التشغيلة (Batch)</th></tr>\n"
    for row in doc.items:
        batch = row.batch_no or '-'
        items_html += f"<tr><td>{row.item_name}</td><td>{row.qty} {row.uom}</td><td dir='ltr' style='text-align: right;'>{batch}</td></tr>\n"
    items_html += "</table>"
    
    message = f"""
    <div style="direction: rtl; text-align: right; font-family: Tahoma, Arial, sans-serif; line-height: 1.6; color: #333;">
        <h3 style="color: #2b8a3e; border-bottom: 1px solid #eee; padding-bottom: 10px;">تم صرف بضاعة ومحولة في الطريق</h3>
        <p>مرحباً،</p>
        <p>قام أمين المخزن بصرف واعتماد الشحنة <strong>{doc.name}</strong> وهي الآن مسجلة كـ "بضاعة في الطريق".</p>
        <br>
        <p><strong>تفاصيل الأصناف:</strong></p>
        {items_html}
        <br>
        <div style="background: #fdfdfd; border-right: 4px solid #2b8a3e; padding: 10px; margin-top: 15px;">
            <p style="margin: 0;">يرجى مراجعة الأصناف بدقة وتأكيد الاستلام عبر تطبيق الموبايل فور وصولها.</p>
        </div>
    </div>
    """
    
    if users_to_notify:
        frappe.sendmail(
            recipients=list(users_to_notify),
            subject=subject,
            message=message
        )
"""
    if not frappe.db.exists("Server Script", script_name):
        doc = frappe.get_doc({
            "doctype": "Server Script",
            "name": script_name,
            "script_type": "DocType Event",
            "reference_doctype": "Stock Entry",
            "doctype_event": "on_submit",
            "script": script_content,
            "module": "Red App"
        })
        doc.insert(ignore_permissions=True)
        print("Created Server Script:", script_name)
    else:
        doc = frappe.get_doc("Server Script", script_name)
        doc.script = script_content
        doc.doctype_event = "on_submit"
        doc.save(ignore_permissions=True)
        print("Updated Server Script:", script_name)
    
    frappe.db.commit()
