import frappe

def execute():
    frappe.init(site='app.alexasfor.com')
    frappe.connect()

    fields_to_add = [
        {
            "fieldname": "custom_credit_limit",
            "label": "سقف الدين",
            "fieldtype": "Currency",
            "insert_after": "customer",
            "read_only": 1
        },
        {
            "fieldname": "custom_outstanding_amount",
            "label": "المديونية الحالية",
            "fieldtype": "Currency",
            "insert_after": "custom_credit_limit",
            "read_only": 1
        },
        {
            "fieldname": "custom_remaining_credit",
            "label": "المتبقي من المديونية",
            "fieldtype": "Currency",
            "insert_after": "custom_outstanding_amount",
            "read_only": 1
        }
    ]

    for doctype in ["Sales Invoice"]:
        for field in fields_to_add:
            if not frappe.db.exists("Custom Field", {"dt": doctype, "fieldname": field["fieldname"]}):
                custom_field = frappe.get_doc({
                    "doctype": "Custom Field",
                    "dt": doctype,
                    "fieldname": field["fieldname"],
                    "label": field["label"],
                    "fieldtype": field["fieldtype"],
                    "insert_after": field["insert_after"],
                    "read_only": field["read_only"]
                })
                custom_field.insert()
                print(f"Added {field['fieldname']} to {doctype}")
            else:
                print(f"Field {field['fieldname']} already exists in {doctype}")

    client_script_code = '''
frappe.ui.form.on("{doctype}", {
    
    // عند فتح الشاشة
    setup: function(frm) {
        // إخفاء حقل الكمية في المخزن لأي شخص ليس "Stock Manager"
        if (!frappe.user.has_role("Stock Manager")) {
            frm.fields_dict['items'].grid.update_docfield_property('actual_qty', 'hidden', 1);
        }
    },

    // بمجرد اختيار العميل
    customer: function(frm) {
        if (frm.doc.customer && frm.doc.company) {
            
            // 1. جلب سقف الدين الخاص بالعميل
            frappe.call({
                method: "erpnext.accounts.party.get_party_details",
                args: {
                    party: frm.doc.customer,
                    party_type: "Customer",
                    company: frm.doc.company
                },
                callback: function(r) {
                    if(r.message) {
                        let credit_limit = flt(r.message.credit_limit);
                        frm.set_value('custom_credit_limit', credit_limit);
                        calculate_remaining_credit(frm);
                    }
                }
            });

            // 2. جلب المديونية الحالية للعميل
            frappe.call({
                method: 'erpnext.accounts.utils.get_balance_on',
                args: {
                    party_type: 'Customer',
                    party: frm.doc.customer,
                    company: frm.doc.company
                },
                callback: function(r) {
                    let outstanding = flt(r.message);
                    frm.set_value('custom_outstanding_amount', outstanding);
                    calculate_remaining_credit(frm);
                }
            });
        }
    },

    // قبل حفظ أو اعتماد المستند (Validation)
    validate: function(frm) {
        let is_valid = true;
        
        // --- 1. التحقق من سقف الدين ---
        // إجمالي الفاتورة الحالية + المديونية القديمة
        let current_total = flt(frm.doc.grand_total);
        let old_debt = flt(frm.doc.custom_outstanding_amount);
        let max_limit = flt(frm.doc.custom_credit_limit);
        
        let new_total_debt = old_debt + current_total;

        // إذا كان هناك سقف دين محدد والمديونية الجديدة ستتخطاه
        if (max_limit > 0 && new_total_debt > max_limit) {
            frappe.msgprint({
                title: __('تنبيه: تخطي سقف الدين'),
                indicator: 'red',
                message: `لا يمكن حفظ المستند. <br><br>المديونية الحالية: ${old_debt}<br>قيمة المستند الحالي: ${current_total}<br>الإجمالي سيصبح: ${new_total_debt}<br><br>وهذا يتخطى سقف الدين المسموح للعميل وهو: <b>${max_limit}</b>`
            });
            is_valid = false;
        }

        // --- 2. التحقق من كميات المخزن ---
        let stock_error_msg = "لا يمكن إتمام العملية للأسباب التالية (نقص في المخزون):<br><br>";
        let has_stock_error = false;

        $.each(frm.doc.items || [], function(i, row) {
            if (flt(row.qty) > flt(row.actual_qty)) {
                has_stock_error = true;
                stock_error_msg += `- الصنف <b>${row.item_code}</b>: الكمية المطلوبة (${row.qty}) أكبر من المتوفر في المخزن (${row.actual_qty}).<br>`;
            }
        });

        if (has_stock_error) {
            frappe.msgprint({
                title: __('تنبيه: رصيد المخزن غير كافٍ'),
                indicator: 'red',
                message: stock_error_msg
            });
            is_valid = false;
        }

        // إذا كان هناك خطأ في الرصيد أو المديونية، نوقف عملية الحفظ
        if (!is_valid) {
            frappe.validated = false;
        }
    }
});

// دالة مساعدة لحساب المتبقي من المديونية
function calculate_remaining_credit(frm) {
    let limit = flt(frm.doc.custom_credit_limit);
    let outstanding = flt(frm.doc.custom_outstanding_amount);

    if (limit > 0) {
        frm.set_value('custom_remaining_credit', limit - outstanding);
    } else {
        frm.set_value('custom_remaining_credit', 0);
    }
}
'''

    for doctype in ["Sales Order", "Sales Invoice"]:
        script_name = f"{doctype} Credit and Stock Check"
        if not frappe.db.exists("Client Script", script_name):
            doc = frappe.get_doc({
                "doctype": "Client Script",
                "dt": doctype,
                "name": script_name,
                "script": client_script_code.replace("{doctype}", doctype),
                "enabled": 1
            })
            doc.insert()
            print(f"Created Client Script for {doctype}")
        else:
            doc = frappe.get_doc("Client Script", script_name)
            doc.script = client_script_code.replace("{doctype}", doctype)
            doc.enabled = 1
            doc.save()
            print(f"Updated Client Script for {doctype}")
            
    frappe.db.commit()

