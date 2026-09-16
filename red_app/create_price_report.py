
import frappe

def create_report():
    report_name = "قائمة أسعار الأصناف"
    if frappe.db.exists("Report", report_name):
        doc = frappe.get_doc("Report", report_name)
    else:
        doc = frappe.new_doc("Report")
        doc.name = report_name
        doc.report_name = report_name
    
    doc.ref_doctype = "Item Price"
    doc.report_type = "Script Report"
    doc.is_standard = "No"
    doc.module = "Selling"
    
    # We will use Script Report and define the python script
    new_script = '''
columns = [
    {"fieldname": "item_code", "label": "كود الصنف", "fieldtype": "Link", "options": "Item", "width": 120},
    {"fieldname": "item_name", "label": "اسم الصنف", "fieldtype": "Data", "width": 200},
    {"fieldname": "item_group", "label": "مجموعة الصنف", "fieldtype": "Link", "options": "Item Group", "width": 150},
    {"fieldname": "price_list", "label": "قائمة الأسعار", "fieldtype": "Link", "options": "Price List", "width": 150},
    {"fieldname": "price_list_rate", "label": "السعر", "fieldtype": "Currency", "options": "currency", "width": 120},
    {"fieldname": "uom", "label": "وحدة القياس", "fieldtype": "Link", "options": "UOM", "width": 100},
    {"fieldname": "currency", "label": "العملة", "fieldtype": "Link", "options": "Currency", "width": 100}
]

conditions = "1=1"
if filters.get("item_group"):
    conditions += " AND i.item_group = %(item_group)s"
if filters.get("price_list"):
    conditions += " AND ip.price_list = %(price_list)s"
if filters.get("item_code"):
    conditions += " AND ip.item_code = %(item_code)s"

sql = "SELECT ip.item_code, ip.item_name, i.item_group, ip.price_list, ip.price_list_rate, ip.uom, ip.currency FROM `tabItem Price` ip LEFT JOIN `tabItem` i ON ip.item_code = i.name WHERE " + conditions + " ORDER BY i.item_group, ip.item_code, ip.price_list"
data = frappe.db.sql(sql, filters, as_dict=1)
'''
    doc.report_script = new_script
    
    # Also add the javascript filters via client script if possible, wait, custom reports don't have built-in JS fields. 
    # Actually frappe.custom_reports allows custom JS ? No, custom script allows JS but not for reports.
    # We can inject standard client script for reports via 'Report' doctype custom js? In v13+ there is 'Client Script' but it applies to forms/lists.
    # Actually Frappe handles filters automatically for Custom Script Reports? No, we need to create a Client Script or just use standard query.
    doc.save(ignore_permissions=True)
    frappe.db.commit()
    print("Report created successfully.")

create_report()
