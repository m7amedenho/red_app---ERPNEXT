frappe.ui.form.on("Purchase Discount Register", {
    refresh(frm) {
        if (frm.doc.purchase_invoice) {
            frm.add_custom_button(__("Open Purchase Invoice"), () => {
                frappe.set_route("Form", "Purchase Invoice", frm.doc.purchase_invoice);
            });
        }
    },
});
