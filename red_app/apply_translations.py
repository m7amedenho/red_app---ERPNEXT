
import frappe

def run():
    translations = {
        "CSV": "ملف CSV",
        "file_type": "نوع الملف",
        "export_records": "سجلات التصدير",
        "Alias": "الاسم المختصر",
        "Allow sales invoice creation without sales order": "السماح بإنشاء فاتورة مبيعات بدون طلبية مبيعات",
        "Allow sales invoice creation without delivery note": "السماح بإنشاء فاتورة مبيعات بدون إذن تسليم",
        "Mobile Created At": "تاريخ الإنشاء من الجوال",
        "Mobile Latitude Longitude": "إحداثيات الجوال",
        "Mobile UUID": "المعرف الفريد للجوال",
        "Bypass credit limit check at sales order": "تجاوز التحقق من الحد الائتماني عند طلبية المبيعات",
        "Overdue Limit": "حد المتأخرات",
        "accounts": "الحسابات",
        "companies": "الشركات",
        "sales_team": "فريق المبيعات",
        "portal_users": "مستخدمو البوابة",
        "supplier_numbers": "أرقام الموردين",
        "Sales Person": "مندوب المبيعات",
        "Sales Persons": "مندوبو المبيعات"
    }

    count = 0
    for source_text, translated_text in translations.items():
        exists = frappe.db.exists("Translation", {"language": "ar", "source_text": source_text})
        if exists:
            doc = frappe.get_doc("Translation", exists)
            if doc.translated_text != translated_text:
                doc.translated_text = translated_text
                doc.save(ignore_permissions=True)
                count += 1
        else:
            frappe.get_doc({
                "doctype": "Translation",
                "language": "ar",
                "source_text": source_text,
                "translated_text": translated_text
            }).insert(ignore_permissions=True)
            count += 1
            
    frappe.db.commit()
    print(f"Updated or added {count} custom translations.")
