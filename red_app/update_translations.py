def run():
    
    import frappe
    
    translations = [
        {"source_text": "Pay", "language": "ar", "translated_text": "صرف"},
        {"source_text": "Payment", "language": "ar", "translated_text": "صرف"},
        {"source_text": "Make Payment", "language": "ar", "translated_text": "إجراء صرف"},
    ]
    
    for t in translations:
        if frappe.db.exists("Translation", {"source_text": t["source_text"], "language": t["language"]}):
            doc = frappe.get_doc("Translation", {"source_text": t["source_text"], "language": t["language"]})
            doc.translated_text = t["translated_text"]
            doc.save(ignore_permissions=True)
        else:
            doc = frappe.new_doc("Translation")
            doc.source_text = t["source_text"]
            doc.language = t["language"]
            doc.translated_text = t["translated_text"]
            doc.insert(ignore_permissions=True)
    
    frappe.db.commit()
    print("Translations updated successfully.")
    