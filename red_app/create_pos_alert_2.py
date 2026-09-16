
import frappe

def create_client_script():
    name = "تنبيه باقي فاتورة نقاط البيع"
    if frappe.db.exists("Client Script", name):
        doc = frappe.get_doc("Client Script", name)
    else:
        doc = frappe.new_doc("Client Script")
        doc.name = name
        doc.dt = "Sales Invoice"
        doc.view = "Form"
        doc.module = "Selling"
        
    doc.script = '''
frappe.ui.form.on('Sales Invoice', {
    validate: function(frm) {
        if (frm.doc.is_pos && frm.doc.paid_amount > frm.doc.grand_total) {
            let change = frm.doc.paid_amount - frm.doc.grand_total;
            frappe.msgprint({
                title: __('تنبيه هام بشأن المبلغ المتبقي'),
                indicator: 'orange',
                message: __('لقد قمت بإدخال مبلغ مدفوع أكبر من إجمالي الفاتورة. <br><br> النظام سيقوم بتسجيل الفارق (<b>' + change + '</b>) كـ <b>"باقي" تم إرجاعه يدوياً للعميل</b>.<br>هذا الفارق <b>لن يُضاف</b> كرصيد دائن أو دفعة مقدمة في كشف حساب العميل.<br><br>إذا كنت ترغب في إبقاء المبلغ في حساب العميل، يرجى مساواة المبلغ المدفوع بإجمالي الفاتورة، وعمل "سند قبض" منفصل بالباقي.')
            });
        }
    }
});
'''
    doc.enabled = 1
    doc.save(ignore_permissions=True)
    frappe.db.commit()
    print("Client script created successfully.")

create_client_script()
