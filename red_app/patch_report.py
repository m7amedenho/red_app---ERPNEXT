import frappe

def run():
    doc = frappe.get_doc("Report", "كشف حساب العميل")
    doc.report_type = "Script Report"
    doc.add_total_row = 1
    
    report_script = '''
from frappe.utils import flt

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
        opening_balance = flt(opening_res[0][0])
    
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

sql = f"SELECT gle.posting_date, gle.party, CASE gle.voucher_type WHEN 'Sales Invoice' THEN 'فاتورة مبيعات' WHEN 'Purchase Invoice' THEN 'فاتورة مشتريات' WHEN 'Payment Entry' THEN 'سند قبض/صرف' WHEN 'Journal Entry' THEN 'قيد يومية' WHEN 'POS Invoice' THEN 'فاتورة نقاط بيع' WHEN 'Delivery Note' THEN 'إذن تسليم' WHEN 'Purchase Receipt' THEN 'إذن استلام مشتريات' WHEN 'Stock Entry' THEN 'حركة مخزون' WHEN 'Asset' THEN 'أصل ثابت' WHEN 'Fees' THEN 'رسوم' ELSE gle.voucher_type END as voucher_type_name, gle.voucher_no, gle.voucher_type, gle.debit, gle.credit, COALESCE(NULLIF(gle.remarks, ''), CONCAT(CASE gle.voucher_type WHEN 'Sales Invoice' THEN 'فاتورة مبيعات' WHEN 'Purchase Invoice' THEN 'فاتورة مشتريات' WHEN 'Payment Entry' THEN 'سند قبض/صرف' WHEN 'Journal Entry' THEN 'قيد يومية' WHEN 'POS Invoice' THEN 'فاتورة نقاط بيع' WHEN 'Delivery Note' THEN 'إذن تسليم' WHEN 'Purchase Receipt' THEN 'إذن استلام مشتريات' WHEN 'Stock Entry' THEN 'حركة مخزون' WHEN 'Asset' THEN 'أصل ثابت' WHEN 'Fees' THEN 'رسوم' ELSE gle.voucher_type END, ' رقم ', gle.voucher_no)) as remarks FROM `tabGL Entry` gle WHERE {conditions} ORDER BY gle.posting_date ASC, gle.creation ASC"
entries = frappe.db.sql(sql, filters, as_dict=1)

balance = opening_balance
for entry in entries:
    balance += flt(entry.debit) - flt(entry.credit)
    entry.balance = balance
    data.append(entry)

result = columns, data
'''
    doc.report_script = report_script
    doc.save(ignore_permissions=True)
    frappe.db.commit()
    print("Report updated successfully to Script Report with running balance and totals.")
