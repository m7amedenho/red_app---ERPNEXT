
import os
import frappe

def execute():
    try:
        app_path = frappe.get_app_path('red_app')
        translations_dir = os.path.join(app_path, 'translations')
        
        if not os.path.exists(translations_dir):
            os.makedirs(translations_dir)
            
        ar_csv_path = os.path.join(translations_dir, 'ar.csv')
        
        translations_to_add = {
            "Document Item": "عنصر المستند",
            "Customer Visit": "زيارة العميل",
            "Treasury": "الخزينة",
            "Treasury Allowed User": "مستخدم الخزينة المسموح له",
            "Treasury Department Link": "ربط الخزينة بالقسم",
            "Treasury Employee": "موظف الخزينة",
            "Item Name": "اسم العنصر",
            "Disabled": "معطل"
        }
        
        existing_translations = {}
        if os.path.exists(ar_csv_path):
            with open(ar_csv_path, 'r', encoding='utf-8') as f:
                for line in f:
                    if ',' in line:
                        parts = line.strip().split(',')
                        if len(parts) >= 2:
                            existing_translations[parts[0]] = parts[1]
        
        added = 0
        with open(ar_csv_path, 'a', encoding='utf-8') as f:
            for source, target in translations_to_add.items():
                if source not in existing_translations:
                    f.write(f"{source},{target}\n")
                    added += 1
                    
        print(f"===TRANSLATIONS_ADDED:{added}===")
        
    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
