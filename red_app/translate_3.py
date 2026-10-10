
import os
import frappe

def execute():
    try:
        app_path = frappe.get_app_path('red_app')
        translations_dir = os.path.join(app_path, 'translations')
        ar_csv_path = os.path.join(translations_dir, 'ar.csv')
        
        translations_to_add = {
            "Representative profitability": "ربحية مندوب",
            "Treasury Management": "إدارة الخزينة",
            "Sales Representative Management": "إدارة المناديب"
        }
        
        existing = {}
        if os.path.exists(ar_csv_path):
            with open(ar_csv_path, 'r', encoding='utf-8') as f:
                for line in f:
                    if ',' in line:
                        parts = line.strip().split(',')
                        if len(parts) >= 2:
                            existing[parts[0]] = parts[1]
                            
        with open(ar_csv_path, 'a', encoding='utf-8') as f:
            for s, t in translations_to_add.items():
                if s not in existing:
                    f.write(f"{s},{t}\n")
                    
        print("===TRANSLATIONS_DONE===")
        
    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
