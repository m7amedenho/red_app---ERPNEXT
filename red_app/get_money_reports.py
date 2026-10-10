
import frappe
import json

def execute():
    try:
        # Modules generally related to money
        finance_modules = ['Accounts', 'Selling', 'Buying', 'Payroll', 'Red App', 'Expenses', 'Taxes']
        
        reports = frappe.get_all("Report", fields=["name", "module", "ref_doctype"])
        
        money_keywords = [
            'ledger', 'account', 'balance', 'sales', 'purchase', 'profit', 'expense', 
            'payment', 'cash', 'bank', 'invoice', 'tax', 'commission', 'cost', 'receivable', 
            'payable', 'financial', 'billing', 'budget', 'salary', 'payroll',
            'حساب', 'أستاذ', 'مبيعات', 'مشتريات', 'ربح', 'مصروف', 'دفع', 'نقد', 'بنك', 'فاتورة',
            'ضريبة', 'عمولة', 'تكلفة', 'مالي', 'ميزانية', 'راتب', 'مديونية'
        ]
        
        filtered_reports = []
        for r in reports:
            # Check if module is financial
            is_money_related = False
            if r.module in finance_modules:
                is_money_related = True
            
            # Check keywords in name
            name_lower = r.name.lower()
            for kw in money_keywords:
                if kw in name_lower:
                    is_money_related = True
                    break
                    
            if is_money_related:
                filtered_reports.append(r.name)
                
        out = {"money_reports": sorted(list(set(filtered_reports)))}
        
        print("===DATA_START===")
        print(json.dumps(out))
        print("===DATA_END===")

    except Exception as e:
        import traceback
        print("===ERROR_START===")
        print(traceback.format_exc())
        print("===ERROR_END===")
