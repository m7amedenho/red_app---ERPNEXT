def run():
    
    import frappe
    
    report = frappe.get_doc("Report", "كشف حساب العميل")
    old_script = report.report_script
    
    # 1. Update Columns
    new_script = old_script.replace(
        '{"fieldname": "party", "label": "العميل", "fieldtype": "Link", "options": "Customer", "width": 180}',
        '{"fieldname": "party", "label": "كود العميل", "fieldtype": "Link", "options": "Customer", "width": 120},\n    {"fieldname": "customer_name", "label": "اسم العميل", "fieldtype": "Data", "width": 180}'
    )
    
    # 2. Update opening balance row
    old_ob = '''        result_data.append({
                "party": filters.get("customer"),
                "voucher_type_name": "رصيد افتتاحي",
                "balance": opening_balance
            })'''
    new_ob = '''        result_data.append({
                "party": filters.get("customer"),
                "customer_name": frappe.db.get_value("Customer", filters.get("customer"), "customer_name") if filters.get("customer") else "",
                "voucher_type_name": "رصيد افتتاحي",
                "balance": opening_balance
            })'''
    new_script = new_script.replace(old_ob, new_ob)
    
    # 3. Update SQL query
    old_sql_select = "SELECT gle.posting_date, gle.party,"
    new_sql_select = "SELECT gle.posting_date, gle.party, (SELECT customer_name FROM `tabCustomer` WHERE name = gle.party) as customer_name,"
    new_script = new_script.replace(old_sql_select, new_sql_select)
    
    report.report_script = new_script
    report.save(ignore_permissions=True)
    frappe.db.commit()
    print("Customer Statement Report updated with Customer Name.")
    