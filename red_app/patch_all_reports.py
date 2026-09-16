import frappe

def run():
    # 1. Update كشف حساب العميل
    try:
        doc1 = frappe.get_doc("Report", "كشف حساب العميل")
        script1 = '''
columns = [
    {"fieldname": "posting_date", "label": "التاريخ", "fieldtype": "Date", "width": 100},
    {"fieldname": "party", "label": "العميل", "fieldtype": "Link", "options": "Customer", "width": 180},
    {"fieldname": "voucher_type_name", "label": "نوع المستند", "fieldtype": "Data", "width": 150},
    {"fieldname": "voucher_no", "label": "رقم المستند", "fieldtype": "Dynamic Link", "options": "voucher_type", "width": 150},
    {"fieldname": "voucher_type", "label": "voucher_type", "fieldtype": "Data", "hidden": 1},
    {"fieldname": "debit", "label": "مدين", "fieldtype": "Currency", "width": 120},
    {"fieldname": "credit", "label": "دائن", "fieldtype": "Currency", "width": 120},
    {"fieldname": "balance", "label": "الرصيد", "fieldtype": "Currency", "width": 120},
    {"fieldname": "remarks", "label": "ملاحظات", "fieldtype": "Data", "width": 280}
]

data = []
conditions = "gle.docstatus = 1 AND gle.is_cancelled = 0 AND gle.party_type = 'Customer'"
if filters.get("customer"):
    conditions += " AND gle.party = %(customer)s"

opening_balance = 0.0

if filters.get("from_date"):
    opening_sql = f"SELECT SUM(debit) - SUM(credit) FROM `tabGL Entry` gle WHERE {conditions} AND gle.posting_date < %(from_date)s"
    opening_res = frappe.db.sql(opening_sql, filters)
    if opening_res and opening_res[0][0]:
        opening_balance = float(opening_res[0][0])
    
    if opening_balance != 0:
        data.append({
            "party": filters.get("customer"),
            "voucher_type_name": "رصيد افتتاحي",
            "balance": opening_balance
        })

if filters.get("from_date"):
    conditions += " AND gle.posting_date >= %(from_date)s"
if filters.get("to_date"):
    conditions += " AND gle.posting_date <= %(to_date)s"

sql = f"SELECT gle.posting_date, gle.party, CASE gle.voucher_type WHEN 'Sales Invoice' THEN 'فاتورة مبيعات' WHEN 'Purchase Invoice' THEN 'فاتورة مشتريات' WHEN 'Payment Entry' THEN CASE (SELECT pe.payment_type FROM `tabPayment Entry` pe WHERE pe.name = gle.voucher_no) WHEN 'Receive' THEN 'سند قبض' WHEN 'Pay' THEN 'سند صرف' WHEN 'Internal Transfer' THEN 'تحويل بنكي' ELSE 'سند قبض/صرف' END WHEN 'Journal Entry' THEN 'قيد يومية' WHEN 'POS Invoice' THEN 'فاتورة نقاط بيع' WHEN 'Delivery Note' THEN 'إذن تسليم' WHEN 'Purchase Receipt' THEN 'إذن استلام مشتريات' WHEN 'Stock Entry' THEN 'حركة مخزون' WHEN 'Asset' THEN 'أصل ثابت' WHEN 'Fees' THEN 'رسوم' ELSE gle.voucher_type END as voucher_type_name, gle.voucher_no, gle.voucher_type, gle.debit, gle.credit, COALESCE(NULLIF(gle.remarks, ''), CONCAT(CASE gle.voucher_type WHEN 'Sales Invoice' THEN 'فاتورة مبيعات' WHEN 'Purchase Invoice' THEN 'فاتورة مشتريات' WHEN 'Payment Entry' THEN CASE (SELECT pe.payment_type FROM `tabPayment Entry` pe WHERE pe.name = gle.voucher_no) WHEN 'Receive' THEN 'سند قبض' WHEN 'Pay' THEN 'سند صرف' WHEN 'Internal Transfer' THEN 'تحويل بنكي' ELSE 'سند قبض/صرف' END WHEN 'Journal Entry' THEN 'قيد يومية' WHEN 'POS Invoice' THEN 'فاتورة نقاط بيع' WHEN 'Delivery Note' THEN 'إذن تسليم' WHEN 'Purchase Receipt' THEN 'إذن استلام مشتريات' WHEN 'Stock Entry' THEN 'حركة مخزون' WHEN 'Asset' THEN 'أصل ثابت' WHEN 'Fees' THEN 'رسوم' ELSE gle.voucher_type END, ' رقم ', gle.voucher_no)) as remarks FROM `tabGL Entry` gle WHERE {conditions} ORDER BY gle.posting_date ASC, gle.creation ASC"
entries = frappe.db.sql(sql, filters, as_dict=1)

balance = opening_balance
for entry in entries:
    balance += float(entry.debit) - float(entry.credit)
    entry.balance = balance
    data.append(entry)

result = columns, data
'''
        doc1.report_script = script1
        doc1.save(ignore_permissions=True)
        print("Updated كشف حساب العميل")
    except Exception as e:
        print(f"Error updating Customer Statement: {e}")

    # 2. Update دفتر الأستاذ التفصيلي
    try:
        doc2 = frappe.get_doc("Report", "دفتر الأستاذ التفصيلي")
        doc2.report_type = "Script Report"
        doc2.add_total_row = 1
        
        script2 = '''
columns = [
    {"fieldname": "posting_date", "label": "التاريخ", "fieldtype": "Date", "width": 100},
    {"fieldname": "account", "label": "الحساب", "fieldtype": "Link", "options": "Account", "width": 200},
    {"fieldname": "party", "label": "الطرف", "fieldtype": "Data", "width": 150},
    {"fieldname": "voucher_type_name", "label": "نوع المستند", "fieldtype": "Data", "width": 140},
    {"fieldname": "voucher_no", "label": "رقم المستند", "fieldtype": "Dynamic Link", "options": "voucher_type", "width": 150},
    {"fieldname": "voucher_type", "label": "voucher_type", "fieldtype": "Data", "hidden": 1},
    {"fieldname": "debit", "label": "مدين", "fieldtype": "Currency", "width": 120},
    {"fieldname": "credit", "label": "دائن", "fieldtype": "Currency", "width": 120},
    {"fieldname": "balance", "label": "الرصيد", "fieldtype": "Currency", "width": 120},
    {"fieldname": "against", "label": "مقابل", "fieldtype": "Data", "width": 200},
    {"fieldname": "remarks", "label": "ملاحظات", "fieldtype": "Data", "width": 280}
]

data = []
conditions = "gle.docstatus = 1 AND gle.is_cancelled = 0"
if filters.get("company"):
    conditions += " AND gle.company = %(company)s"
if filters.get("account"):
    conditions += " AND gle.account = %(account)s"
if filters.get("party"):
    conditions += " AND gle.party = %(party)s"

opening_balance = 0.0

if filters.get("from_date"):
    opening_sql = f"SELECT SUM(debit) - SUM(credit) FROM `tabGL Entry` gle WHERE {conditions} AND gle.posting_date < %(from_date)s"
    opening_res = frappe.db.sql(opening_sql, filters)
    if opening_res and opening_res[0][0]:
        opening_balance = float(opening_res[0][0])
    
    if opening_balance != 0:
        data.append({
            "account": filters.get("account"),
            "party": filters.get("party"),
            "voucher_type_name": "رصيد افتتاحي",
            "balance": opening_balance
        })

if filters.get("from_date"):
    conditions += " AND gle.posting_date >= %(from_date)s"
if filters.get("to_date"):
    conditions += " AND gle.posting_date <= %(to_date)s"

sql = f"SELECT gle.posting_date, gle.account, CASE gle.voucher_type WHEN 'Sales Invoice' THEN 'فاتورة مبيعات' WHEN 'Purchase Invoice' THEN 'فاتورة مشتريات' WHEN 'Payment Entry' THEN CASE (SELECT pe.payment_type FROM `tabPayment Entry` pe WHERE pe.name = gle.voucher_no) WHEN 'Receive' THEN 'سند قبض' WHEN 'Pay' THEN 'سند صرف' WHEN 'Internal Transfer' THEN 'تحويل بنكي' ELSE 'سند قبض/صرف' END WHEN 'Journal Entry' THEN 'قيد يومية' WHEN 'POS Invoice' THEN 'فاتورة نقاط بيع' WHEN 'Delivery Note' THEN 'إذن تسليم' WHEN 'Purchase Receipt' THEN 'إذن استلام مشتريات' WHEN 'Stock Entry' THEN 'حركة مخزون' WHEN 'Asset' THEN 'أصل ثابت' WHEN 'Fees' THEN 'رسوم' WHEN 'Expense Claim' THEN 'مطالبة مصروفات' ELSE gle.voucher_type END as voucher_type_name, gle.voucher_no, gle.voucher_type, gle.party, gle.debit, gle.credit, gle.against, COALESCE(NULLIF(gle.remarks, ''), '') as remarks FROM `tabGL Entry` gle WHERE {conditions} ORDER BY gle.posting_date ASC, gle.creation ASC"
entries = frappe.db.sql(sql, filters, as_dict=1)

balance = opening_balance
for entry in entries:
    balance += float(entry.debit) - float(entry.credit)
    entry.balance = balance
    data.append(entry)

result = columns, data
'''
        doc2.report_script = script2
        doc2.save(ignore_permissions=True)
        print("Updated دفتر الأستاذ التفصيلي")
    except Exception as e:
        print(f"Error updating Detailed GL: {e}")

    frappe.db.commit()

