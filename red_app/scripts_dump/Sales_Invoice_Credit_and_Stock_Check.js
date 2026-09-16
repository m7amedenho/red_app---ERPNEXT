
frappe.ui.form.on("Sales Invoice", {
    setup: function(frm) {
        // إخفاء حقل الكمية في المخزن لأي شخص ليس Stock Manager
        if (!frappe.user.has_role("Stock Manager")) {
            frm.fields_dict['items'].grid.update_docfield_property('actual_qty', 'hidden', 1);
        }
    },

    refresh: function(frm) {
        if (!frappe.user.has_role("Stock Manager")) {
            frm.fields_dict['items'].grid.update_docfield_property('actual_qty', 'hidden', 1);
        }
        // تحديث البيانات إذا كانت الفاتورة/الطلبية مفتوحة مسبقاً
        if (frm.doc.customer && frm.doc.company && !frm.doc.custom_credit_limit && !frm.doc.custom_outstanding_amount) {
            frm.trigger('customer');
        }
    },

    customer: function(frm) {
        if (frm.doc.customer && frm.doc.company) {
            frappe.call({
                method: "red_app.api.get_customer_financial_summary",
                args: {
                    customer: frm.doc.customer,
                    company: frm.doc.company
                },
                callback: function(r) {
                    if (r && r.message) {
                        let d = r.message;
                        frm.set_value('custom_credit_limit', flt(d.credit_limit));
                        frm.set_value('custom_outstanding_amount', flt(d.outstanding_amount));
                        frm.set_value('custom_remaining_credit', flt(d.remaining_credit));
                    }
                }
            });
        } else {
            frm.set_value('custom_credit_limit', 0);
            frm.set_value('custom_outstanding_amount', 0);
            frm.set_value('custom_remaining_credit', 0);
        }
    },

    company: function(frm) {
        if (frm.doc.customer) {
            frm.trigger('customer');
        }
    },

    validate: function(frm) {
        let is_valid = true;
        
        // 1. التحقق من سقف الدين
        let current_total = flt(frm.doc.grand_total);
        let old_debt = flt(frm.doc.custom_outstanding_amount);
        let max_limit = flt(frm.doc.custom_credit_limit);
        let new_total_debt = old_debt + current_total;

        if (max_limit > 0 && new_total_debt > max_limit) {
            let diff = new_total_debt - max_limit;
            frappe.msgprint({
                title: __('تنبيه: تخطي سقف الدين'),
                indicator: 'red',
                message: `لا يمكن حفظ أو اعتماد المستند.<br><br>` +
                         `• <b>سقف الدين المسموح:</b> ${max_limit}<br>` +
                         `• <b>المديونية الحالية:</b> ${old_debt}<br>` +
                         `• <b>قيمة المستند الحالي:</b> ${current_total}<br>` +
                         `• <b>إجمالي المديونية الجديد:</b> ${new_total_debt}<br><br>` +
                         `المبلغ يتجاوز سقف الدين بمقدار: <b>${diff}</b>`
            });
            is_valid = false;
        }

        // 2. التحقق من كميات المخزن
        let stock_errors = [];
        $.each(frm.doc.items || [], function(i, row) {
            let req_qty = flt(row.qty);
            let available_qty = flt(row.actual_qty);
            if (req_qty > available_qty) {
                stock_errors.push(`• الصنف <b>${row.item_code || row.item_name}</b>: المطلوب (${req_qty}) أكبر من المتوفر بالمخزن (${available_qty})`);
            }
        });

        if (stock_errors.length > 0) {
            frappe.msgprint({
                title: __('تنبيه: رصيد المخزن غير كافٍ'),
                indicator: 'red',
                message: `لا يمكن حفظ المستند للأسباب التالية (نقص في المخزون):<br><br>` + stock_errors.join('<br>')
            });
            is_valid = false;
        }

        if (!is_valid) {
            frappe.validated = false;
        }
    }
});
