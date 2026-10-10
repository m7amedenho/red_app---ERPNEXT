
import frappe

def run():
    exists = frappe.db.exists("Translation", {"language": "ar", "source_text": "Sales Persons"})
    if exists:
        doc = frappe.get_doc("Translation", exists)
        doc.translated_text = "مندوبين المبيعات"
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        print("Updated translation for Sales Persons to مندوبين المبيعات")
    else:
        frappe.get_doc({
            "doctype": "Translation",
            "language": "ar",
            "source_text": "Sales Persons",
            "translated_text": "مندوبين المبيعات"
        }).insert(ignore_permissions=True)
        frappe.db.commit()
        print("Added new translation for Sales Persons to مندوبين المبيعات")
